from __future__ import annotations
import json, time, urllib.request, urllib.error
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from .providers import Provider

class Status(str, Enum):
    OK = "OK"; DEGRADED = "DEGRADED"; DOWN = "DOWN"; COOLDOWN = "COOLDOWN"
    @property
    def light(self): return {"OK":"🟢","DEGRADED":"🟡","DOWN":"🔴","COOLDOWN":"🟠"}[self.value]

@dataclass
class Check:
    provider: str; status: Status; latency_ms: float | None
    detail: str; ts: float = field(default_factory=time.time)
    def to_dict(self):
        return {"provider": self.provider, "status": self.status.value,
                "light": self.status.light, "latency_ms": self.latency_ms,
                "detail": self.detail, "ts": self.ts}

class HealthMonitor:
    """Checks providers, classifies, keeps history + cooldowns. Demo = offline."""
    def __init__(self, providers, history_path=None, cooldown_s=60.0,
                 degraded_ms=1500.0, clock=time.time):
        self.providers = list(providers)
        self.history_path = Path(history_path) if history_path else None
        self.cooldown_s, self.degraded_ms, self.clock = cooldown_s, degraded_ms, clock
        self.history: list[Check] = []
        self._cooldown_until: dict[str, float] = {}
        self._failures: dict[str, int] = {}

    # --- probing -------------------------------------------------------
    def _probe_demo(self, p: Provider) -> Check:
        # health probes do not consume the simulated task-call budget
        if p.demo_fail_after is not None and p._calls > p.demo_fail_after:
            return Check(p.name, Status.DOWN, None,
                         f"simulated outage after {p.demo_fail_after} call(s) (HTTP 503)")
        if p.demo_status >= 500:
            return Check(p.name, Status.DOWN, None, f"HTTP {p.demo_status}")
        lat = p.demo_latency_ms
        st = Status.DEGRADED if lat > self.degraded_ms else Status.OK
        return Check(p.name, st, lat, f"HTTP {p.demo_status} (mock)")

    def _probe_http(self, p: Provider) -> Check:
        url = p.base_url.rstrip("/") + p.health_path
        req = urllib.request.Request(url, headers={"User-Agent": "multi-agent-manager/1.0"})
        # key is sent only if user configured env var; never logged/printed
        import os
        if p.api_key_env and os.environ.get(p.api_key_env):
            req.add_header("Authorization", "Bearer " + os.environ[p.api_key_env])
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=p.timeout_s) as r:
                lat = (time.perf_counter() - t0) * 1000
                st = Status.DEGRADED if lat > self.degraded_ms else Status.OK
                return Check(p.name, st, round(lat, 1), f"HTTP {r.status}")
        except urllib.error.HTTPError as e:
            lat = (time.perf_counter() - t0) * 1000
            # 401/403 = reachable but auth issue -> degraded, not down
            st = Status.DEGRADED if e.code in (401, 403, 404) else Status.DOWN
            return Check(p.name, st, round(lat, 1), f"HTTP {e.code}")
        except Exception as e:  # timeout / DNS / refused
            return Check(p.name, Status.DOWN, None, type(e).__name__)

    def check(self, p: Provider) -> Check:
        now = self.clock()
        if self._cooldown_until.get(p.name, 0) > now:
            c = Check(p.name, Status.COOLDOWN, None,
                      f"cooling down {self._cooldown_until[p.name]-now:.0f}s more")
            self._record(c); return c
        c = self._probe_demo(p) if p.base_url.startswith("mock://") else self._probe_http(p)
        if c.status is Status.DOWN:
            self._failures[p.name] = self._failures.get(p.name, 0) + 1
            self._cooldown_until[p.name] = now + self.cooldown_s
        else:
            self._failures[p.name] = 0
        self._record(c); return c

    def _record(self, c: Check):
        self.history.append(c)
        if self.history_path:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            with self.history_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(c.to_dict()) + "\n")

    def check_all(self) -> list[Check]:
        return [self.check(p) for p in self.providers]

    def latest(self) -> dict[str, Check]:
        out = {}
        for c in self.history: out[c.provider] = c
        return out

    # --- board ---------------------------------------------------------
    def board(self) -> dict:
        latest = self.latest()
        rows = []
        for p in self.providers:
            c = latest.get(p.name)
            rows.append({"provider": p.name, "model": p.model, "paid": p.paid,
                         "status": c.status.value if c else "UNKNOWN",
                         "light": c.status.light if c else "⚪",
                         "latency_ms": c.latency_ms if c else None,
                         "detail": c.detail if c else "not checked yet",
                         "failures": self._failures.get(p.name, 0)})
        healthy = sum(1 for r in rows if r["status"] == "OK")
        return {"providers": rows, "healthy": healthy, "total": len(rows)}

    def board_markdown(self) -> str:
        b = self.board()
        lines = [f"# Multi-Agent Manager — provider board ({b['healthy']}/{b['total']} healthy)", "",
                 "| | Provider | Model | Paid | Latency | Detail |",
                 "|---|---|---|---|---|---|"]
        for r in b["providers"]:
            lat = f"{r['latency_ms']:.0f} ms" if r["latency_ms"] is not None else "—"
            lines.append(f"| {r['light']} {r['status']} | {r['provider']} | {r['model']} | "
                         f"{'yes' if r['paid'] else 'no'} | {lat} | {r['detail']} |")
        return "\n".join(lines) + "\n"
