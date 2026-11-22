"""Application Entry Point for eSim Automated Tool Manager.
Supports both interactive Desktop GUI and headless command-line diagnostics.
"""

import argparse
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core import __version__
from core.logger import setup_logger
from core.system_scanner import SystemScanner
from core.repair_manager import RepairManager
from core.configuration_manager import ConfigurationManager

logger = setup_logger()


def run_cli_scan(as_json: bool = False, dry_run: bool = False) -> int:
    """Executes headless terminal scan and prints comprehensive report."""
    cfg = ConfigurationManager()
    if dry_run:
        cfg.set_runtime_dry_run(True)

    scanner = SystemScanner(config_manager=cfg)
    report = scanner.scan(progress_callback=lambda p, m: print(f"[{p:3d}%] {m}", file=sys.stderr))

    if as_json:
        print(report.export_json())
    else:
        print("\n" + report.export_text())

    return 0 if not report.issues else 1


def run_cli_repair() -> int:
    """Executes safe automatic repairs from the terminal."""
    cfg = ConfigurationManager()
    repair_mgr = RepairManager(config_manager=cfg)
    proposals = repair_mgr.diagnose_all_issues()

    if not proposals:
        print("✓ No repairable configuration or dependency issues detected.")
        return 0

    print(f"Found {len(proposals)} repair proposal(s):")
    for idx, p in enumerate(proposals, start=1):
        print(f"  [{idx}] {p.title} -> {p.suggested_solution}")

    confirm = input("\nDo you wish to apply all safe repairs? (y/N): ").strip().lower()
    if confirm not in ["y", "yes"]:
        print("Repair aborted by user.")
        return 0

    success_count = 0
    for p in proposals:
        res = repair_mgr.execute_repair(p, user_confirmed=True)
        symbol = "✓" if res.success else "✗"
        print(f"  {symbol} {p.title}: {res.message}")
        if res.success:
            success_count += 1

    print(f"\nApplied {success_count}/{len(proposals)} repairs successfully.")
    return 0 if success_count == len(proposals) else 1


def launch_gui() -> int:
    """Launches the CustomTkinter desktop interface."""
    try:
        from gui.main_window import MainWindow
        app = MainWindow()
        app.mainloop()
        return 0
    except Exception as exc:
        logger.exception("Fatal error launching GUI: %s", exc)
        print(f"Error launching GUI: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    """Main CLI and GUI dispatch parser."""
    parser = argparse.ArgumentParser(
        description="eSim Automated Tool Manager - EDA Toolchain Management & Diagnostics",
        prog="esim-tool-manager"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--scan", action="store_true", help="Run full environment scan and output report to stdout")
    parser.add_argument("--json", action="store_true", help="Format scan output as JSON (used with --scan)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without executing real changes")
    parser.add_argument("--repair-all", action="store_true", help="Diagnose and apply safe automated repairs via CLI")

    args = parser.parse_args()

    if args.scan:
        return run_cli_scan(as_json=args.json, dry_run=args.dry_run)
    elif args.repair_all:
        return run_cli_repair()
    else:
        return launch_gui()


if __name__ == "__main__":
    sys.exit(main())
