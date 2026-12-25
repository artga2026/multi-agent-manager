from __future__ import annotations
import json, os
from dataclasses import dataclass, field, asdict
from pathlib import Path

@dataclass
class Provider:
    name: str
    base_url: str = ""
    health_path: str = "/health"
    model: str = ""
    paid: bool = False
    api_key_env: str = ""          # name of env var only; value never stored/printed
    priority: int = 100
    timeout_s: float = 5.0
    # demo simulation fields (offline)
    demo_latency_ms: float = 120.0
    demo_fail_after: int | None = None   # fail after N successful calls
    demo_status: int = 200
    _calls: int = field(default=0, repr=False)

    def has_key(self) -> bool:
        return bool(self.api_key_env and os.environ.get(self.api_key_env))

    def public(self) -> dict:
        d = asdict(self); d.pop("_calls", None)
        d["key_configured"] = self.has_key() if self.api_key_env else None
        return d

def demo_providers() -> list[Provider]:
    """Offline fake providers: one falls mid-task, one healthy, one paid."""
    return [
        Provider("alpha-free", "mock://alpha", model="alpha-1", priority=1,
                 demo_latency_ms=90, demo_fail_after=1),
        Provider("beta-free", "mock://beta", model="beta-2", priority=2,
                 demo_latency_ms=140),
        Provider("gamma-paid", "mock://gamma", model="gamma-pro", priority=3,
                 paid=True, demo_latency_ms=60),
    ]

def load_providers(path: str | Path) -> list[Provider]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data["providers"] if isinstance(data, dict) else data
    out = []
    for it in items:
        allowed = {k: v for k, v in it.items() if k in Provider.__dataclass_fields__ and not k.startswith("_")}
        out.append(Provider(**allowed))
    return sorted(out, key=lambda p: p.priority)

def save_example_config(path: str | Path) -> None:
    cfg = {"providers": [
        {"name": "my-provider", "base_url": "https://api.example.com",
         "health_path": "/v1/models", "model": "model-name", "paid": False,
         "api_key_env": "MY_PROVIDER_API_KEY", "priority": 1},
    ]}
    Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
