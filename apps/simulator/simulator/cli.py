import argparse
import asyncio
import json
from pathlib import Path

from .runner import run_scenario
from .scenarios import NAMES


async def main(args):
    reports = []
    for name in NAMES if args.scenario == "all" else (args.scenario,):
        report = await run_scenario(name, args.base_url, args.steps)
        reports.append(report)
        print(
            f"{'PASS' if report['passed'] else 'FAIL'} [SIMULATION] {name}: "
            f"{', '.join(report['observed_kinds']) or 'no hazard warnings'}",
            flush=True,
        )
    if args.output:
        Path(args.output).write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return 0 if all(report["passed"] for report in reports) else 1


def entry():
    parser = argparse.ArgumentParser(
        description="FogRadar synthetic traffic only; never live sessions"
    )
    parser.add_argument("--scenario", choices=(*NAMES, "all"), default="stationary")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument(
        "--output", help="Optional JSON report path (synthetic data only)"
    )
    try:
        raise SystemExit(asyncio.run(main(parser.parse_args())))
    except (RuntimeError, ValueError) as error:
        parser.exit(1, f"Simulation failed: {error}\n")


if __name__ == "__main__":
    entry()
