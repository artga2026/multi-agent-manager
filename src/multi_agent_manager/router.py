from __future__ import annotations
from dataclasses import dataclass, field
from .health import HealthMonitor, Status
from .providers import Provider

class ProviderDown(Exception): pass
class NoProviderAvailable(Exception): pass

@dataclass
class Switch:
    from_provider: str; to_provider: str; reason: str
    def to_dict(self): return self.__dict__.copy()

@dataclass
class RouteResult:
    provider: str; model: str; output: str
    attempts: list[str] = field(default_factory=list)
    switches: list[Switch] = field(default_factory=list)
    def to_dict(self):
        return {"provider": self.provider, "model": self.model, "output": self.output,
                "attempts": self.attempts, "switches": [s.to_dict() for s in self.switches]}

class Router:
    """Picks healthiest provider, fails over with bounded retries.
    Paid providers are NEVER used unless allow_paid=True (explicit opt-in)."""
    def __init__(self, monitor: HealthMonitor, allow_paid: bool = False, max_attempts: int = 4):
        self.monitor, self.allow_paid, self.max_attempts = monitor, allow_paid, max_attempts
        self.log: list[Switch] = []

    def candidates(self) -> list[Provider]:
        latest = self.monitor.latest()
        def score(p: Provider):
            c = latest.get(p.name)
            rank = {"OK":0,"DEGRADED":1,"COOLDOWN":3,"DOWN":4}.get(c.status.value, 2) if c else 2
            lat = c.latency_ms if c and c.latency_ms is not None else 9999
            return (rank, p.priority, lat)
        pool = [p for p in self.monitor.providers if self.allow_paid or not p.paid]
        return sorted(pool, key=score)

    def _call_demo(self, p: Provider, task: str) -> str:
        p._calls += 1  # simulated task call; may trigger the scripted outage
        c = self.monitor.check(p)
        if c.status in (Status.DOWN, Status.COOLDOWN):
            raise ProviderDown(f"{p.name}: {c.detail}")
        return f"[{p.model}] completed: {task}"

    def run(self, task: str, call=None) -> RouteResult:
        """call(provider, task)->str may raise ProviderDown. Default: demo call."""
        call = call or self._call_demo
        attempts, switches, last_err = [], [], None
        tried = []
        for attempt in range(self.max_attempts):
            cands = [p for p in self.candidates() if p.name not in tried]
            if not cands: break
            p = cands[0]; tried.append(p.name); attempts.append(p.name)
            try:
                out = call(p, task)
                return RouteResult(p.name, p.model, out, attempts, switches)
            except ProviderDown as e:
                last_err = e
                nxt = [q for q in self.candidates() if q.name not in tried]
                if nxt:
                    sw = Switch(p.name, nxt[0].name, str(e))
                    switches.append(sw); self.log.append(sw)
        raise NoProviderAvailable(
            f"no provider available after {attempts}; last error: {last_err}. "
            f"Paid providers {'allowed' if self.allow_paid else 'blocked (opt-in required)'}")
