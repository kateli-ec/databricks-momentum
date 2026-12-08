"""Rebuild every processed output, dashboard dataset and the deck from the data in the repository, with one command.

Stages, in dependency order:

  ground truth -> features -> signal screens -> forecast and contest -> monitors -> dashboard exports -> deck

The default run reuses the committed run-rate reconstruction (data/processed/step2/databricks_draws.npz, a seeded
PyMC fit). --with-rebuild refits it first (slower: three MCMC fits plus the sensitivity refit). --fetch re-collects
the public sources first; it needs network access and a .env file (see .env.example) and changes the data, so it
is never part of the default run. Raw snapshots in data/raw/ are never edited.

Usage:
  uv run python -m src.pipeline                 # rebuild from committed data (no network)
  uv run python -m src.pipeline --with-rebuild  # also refit the run-rate reconstruction
  uv run python -m src.pipeline --list          # print the steps without running them
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Public-data collectors, in the order they were first run. Only with --fetch.
FETCH = [
    "src.collectors.edgar", "src.collectors.peer_kpis", "src.collectors.edgar_refclass", "src.collectors.refclass_tags",
    "src.collectors.pypi", "src.collectors.pypi_system", "src.collectors.npm", "src.collectors.github",
    "src.collectors.github_repos", "src.collectors.github_bundles", "src.collectors.hn", "src.collectors.sec_mentions",
    "src.collectors.stackexchange", "src.collectors.trends", "src.collectors.wikipedia", "src.collectors.greenhouse",
    "src.collectors.usaspending", "src.collectors.usaspending_peers", "src.collectors.customer_stories",
    ("src.features.sec_relationships", "fetch"),
]

# Run-rate reconstruction (MCMC). Only with --with-rebuild.
REBUILD = ["src.models.rebuild_databricks", "src.models.validate_snowflake"]

STEPS = [
    # ground truth and features
    "src.build_ground_truth",
    "src.features.peer_history",
    "src.features.growth_at_scale",
    "src.features.build_features",
    "src.features.customer_groups",
    ("src.features.sec_relationships", "build"),
    # growth drivers and signal screens (Steps 2-4)
    "src.models.drivers",
    "src.models.screen_features",
    "src.models.screen_extended",
    "src.models.screen_horizon",
    "src.models.customer_decomp",
    "src.models.customer_validate",
    "src.models.customer_validate_diag",
    "src.models.peer_costs",
    # analyst-dashboard exports that later models read (sig_series.json, cx_decomp.json)
    "src.site.export_step3b",
    "src.site.export_step4",
    "src.models.screen_tranco",
    # forecast, contest, scorecard, signal ranking, spend sources (Steps 3-5)
    "src.models.forecast",
    "src.models.forecast_diagnostics",
    "src.models.phase0_tests",
    "src.models.direction_contest",
    "src.models.combination_check",
    "src.models.scorecard",
    "src.models.signal_rank",
    "src.models.spend_signals",
    # monitors and the "why" (Steps 6-7)
    "src.models.monitors",
    "src.models.why_checks",
    # remaining dashboard exports and the deck
    "src.site.export_step2",
    "src.site.export_step4b",
    "src.site.export_step5",
    "src.site.export_investor",
    "site/deck/gen.py",
]


def run(step) -> float:
    if isinstance(step, tuple):
        mod, *args = step
        cmd = [sys.executable, "-m", mod, *args]
    elif step.endswith(".py"):
        cmd = [sys.executable, str(ROOT / step)]
    else:
        cmd = [sys.executable, "-m", step]
    t = time.time()
    print(f"\n=== {' '.join(cmd[1:])}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        sys.exit(f"Stopped: {' '.join(cmd[1:])} failed with exit code {r.returncode}.")
    return time.time() - t


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", action="store_true", help="re-collect public sources first (network, .env)")
    ap.add_argument("--with-rebuild", action="store_true", help="refit the run-rate reconstruction (MCMC)")
    ap.add_argument("--list", action="store_true", help="print the steps and exit")
    a = ap.parse_args()
    steps = (FETCH if a.fetch else []) + (REBUILD if a.with_rebuild else []) + STEPS
    if a.with_rebuild and (Path(__file__).parent / "models" / "sensitivity_provided.py").exists():   # not in the public copy
        steps.insert(steps.index("src.models.forecast") + 1, "src.models.sensitivity_provided")
    if a.list:
        print("\n".join(s if isinstance(s, str) else " ".join(s) for s in steps))
        return
    t0, times = time.time(), []
    for s in steps:
        times.append((s, run(s)))
    print(f"\nDone: {len(steps)} steps in {(time.time() - t0) / 60:.1f} min.")


if __name__ == "__main__":
    main()
