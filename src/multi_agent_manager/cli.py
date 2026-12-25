from __future__ import annotations
import argparse, json, sys, tempfile
from pathlib import Path
from .providers import demo_providers, load_providers, save_example_config
from .health import HealthMonitor
from .router import Router, NoProviderAvailable
from .factory import SkillFactory, SkillSpec, UnsafeSpec

def _monitor(args):
    providers = load_providers(args.config) if getattr(args, "config", None) else demo_providers()
    return HealthMonitor(providers, history_path=getattr(args, "history", None))

def demo(out_dir=None) -> dict:
    """Whole story offline: provider falls, switch, skill created+audited+tested."""
    providers = demo_providers()
    mon = HealthMonitor(providers, cooldown_s=60)
    story = []
    mon.check_all(); story.append("1. Board checked: all providers probed (mock, offline).")
    router = Router(mon, allow_paid=False)
    first = router.run("summarize today's report")
    story.append(f"2. Task routed to {first.provider} ({first.model}).")
    second = router.run("summarize tomorrow's report")
    sw = second.switches[0] if second.switches else None
    story.append(f"3. {sw.from_provider} fell mid-task -> switched to {sw.to_provider}. Reason: {sw.reason}" if sw
                 else f"3. Second task completed by {second.provider}.")
    story.append("4. Paid provider gamma-paid was NOT used (no opt-in).")
    out = Path(out_dir) if out_dir else Path(tempfile.mkdtemp(prefix="multi-agent-manager-demo-"))
    factory = SkillFactory()
    made = factory.create(SkillSpec("Invoice Totals",
        "Summarize a CSV of invoices: rows, columns and numeric totals per column."), out)
    story.append(f"5. Skill created: {made['slug']} ({len(made['files'])} files), audit {made['audit_verdict']}.")
    tests = factory.run_generated_tests(made["path"])
    story.append(f"6. Generated skill tests: {'PASS' if tests['ok'] else 'FAIL'}.")
    story.append("7. Nothing installed or published. Human approval is the next gate.")
    return {"story": story, "board": mon.board(), "board_markdown": mon.board_markdown(),
            "first": first.to_dict(), "second": second.to_dict(),
            "skill": made, "skill_tests": tests}

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="multi-agent-manager",
        description="Watch providers, switch models, create verified skills. Local-first.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("health", "board"):
        p = sub.add_parser(name); p.add_argument("--config"); p.add_argument("--history")
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("route"); p.add_argument("task"); p.add_argument("--config")
    p.add_argument("--allow-paid", action="store_true", help="explicit opt-in to paid providers")
    p = sub.add_parser("create-skill"); p.add_argument("name"); p.add_argument("description")
    p.add_argument("--out", default="skills-out")
    p = sub.add_parser("demo"); p.add_argument("--out"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("init-config"); p.add_argument("path", nargs="?", default="providers.json")
    args = ap.parse_args(argv)

    if args.cmd in ("health", "board"):
        mon = _monitor(args); mon.check_all()
        print(json.dumps(mon.board(), indent=2) if args.json else mon.board_markdown())
    elif args.cmd == "route":
        mon = _monitor(args); mon.check_all()
        try:
            r = Router(mon, allow_paid=args.allow_paid).run(args.task)
            print(json.dumps(r.to_dict(), indent=2))
        except NoProviderAvailable as e:
            print(f"NO PROVIDER: {e}", file=sys.stderr); return 2
    elif args.cmd == "create-skill":
        try:
            made = SkillFactory().create(SkillSpec(args.name, args.description), args.out)
            print(json.dumps(made, indent=2))
        except UnsafeSpec as e:
            print("REFUSED unsafe spec:", json.dumps([f.to_dict() for f in e.findings], indent=2),
                  file=sys.stderr); return 3
    elif args.cmd == "demo":
        result = demo(args.out)
        if args.json: print(json.dumps(result, indent=2))
        else:
            print("\n".join(result["story"])); print(); print(result["board_markdown"])
    elif args.cmd == "init-config":
        save_example_config(args.path); print(f"wrote {args.path} (keys via env vars only)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
