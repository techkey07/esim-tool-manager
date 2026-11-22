"""One-Click Complete System Scanner for eSim Environment Readiness."""

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from core.logger import get_logger
from core.os_detector import OSDetector, OSInfo
from core.tool_detector import ToolDetector, ToolInfo
from core.dependency_checker import DependencyChecker, DependencyStatus
from core.compatibility_checker import CompatibilityChecker, CompatibilityStatus
from core.repair_manager import RepairManager, RepairProposal
from core.configuration_manager import ConfigurationManager
from utils.report_generator import generate_text_report, generate_json_report

logger = get_logger()


@dataclass
class ScanReport:
    """Full snapshot of an environment scan."""
    timestamp: str
    target_esim_release: str
    os_info: Dict[str, Any]
    tools: Dict[str, Any]
    python_dependencies: Dict[str, Any]
    issues: List[Dict[str, Any]]
    recommended_repairs: List[Dict[str, Any]]
    readiness_score: float
    total_checks: int
    passed_checks: int
    duration_seconds: float

    def export_text(self) -> str:
        return generate_text_report(self.to_dict())

    def export_json(self) -> str:
        return generate_json_report(self.to_dict())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "target_esim_release": self.target_esim_release,
            "os_info": self.os_info,
            "tools": self.tools,
            "python_dependencies": self.python_dependencies,
            "issues": self.issues,
            "recommended_repairs": self.recommended_repairs,
            "readiness_score": self.readiness_score,
            "total_checks": self.total_checks,
            "passed_checks": self.passed_checks,
            "duration_seconds": self.duration_seconds
        }


class SystemScanner:
    """Orchestrates comprehensive, non-destructive system scans."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        tool_detector: Optional[ToolDetector] = None,
        dep_checker: Optional[DependencyChecker] = None,
        repair_manager: Optional[RepairManager] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.compat_checker = CompatibilityChecker(self.config_mgr)
        self.tool_detector = tool_detector or ToolDetector(self.config_mgr, self.compat_checker)
        self.dep_checker = dep_checker or DependencyChecker(self.config_mgr)
        self.repair_mgr = repair_manager or RepairManager(self.config_mgr, self.tool_detector, self.dep_checker)

    def scan(
        self,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        target_release: Optional[str] = None
    ) -> ScanReport:
        """Executes full environment scan in sequence, reporting progress percentages."""
        start_time = time.time()
        release = target_release or self.config_mgr.get_selected_esim_release()
        logger.info("Initiating One-Click System Scan for target release: %s", release)

        def report(pct: int, msg: str):
            logger.debug("Scan progress [%d%%]: %s", pct, msg)
            if progress_callback:
                try:
                    progress_callback(pct, msg)
                except Exception as exc:
                    logger.warning("Error in scan progress callback: %s", exc)

        # Step 1: Detect OS & Architecture
        report(10, "Detecting operating system, architecture, and package managers...")
        os_info: OSInfo = OSDetector.detect()
        time.sleep(0.05)

        # Step 2: Scan External Tools
        report(30, "Scanning for installed eSim external tools (Ngspice, KiCad, GHDL, Verilator)...")
        tools_dict = self.tool_detector.detect_all(target_release=release)
        time.sleep(0.05)

        # Step 3: Validate Tool Compatibility
        report(55, "Validating tool version compatibility with selected eSim release...")
        tools_data = {}
        issues: List[Dict[str, Any]] = []

        for tid, tinfo in tools_dict.items():
            t_dict = tinfo.to_dict()
            tools_data[tid] = t_dict

            if not tinfo.is_installed:
                if tinfo.is_required:
                    issues.append({
                        "id": f"missing_tool_{tid}",
                        "title": f"Required Tool Missing: {tinfo.name}",
                        "severity": "critical",
                        "description": f"{tinfo.name} is not installed or not found. eSim requires this for {tinfo.category.lower()}.",
                        "suggestion": f"Install {tinfo.name} using the Tool Manager."
                    })
            elif tinfo.status == "Misconfigured":
                issues.append({
                    "id": f"misconfigured_{tid}",
                    "title": f"{tinfo.name} Path Not In Environment PATH",
                    "severity": "warning",
                    "description": f"{tinfo.name} is installed at '{tinfo.executable_path}' but not configured in PATH or settings.",
                    "suggestion": "Use the Repair Center to register this path automatically."
                })
            elif tinfo.compatibility_status == CompatibilityStatus.INCOMPATIBLE.value:
                issues.append({
                    "id": f"incompatible_{tid}",
                    "title": f"Incompatible Version for {tinfo.name}",
                    "severity": "critical",
                    "description": f"Installed {tinfo.name} version {tinfo.installed_version} is incompatible with {release}.",
                    "suggestion": f"Install recommended version ({tinfo.recommended_version})."
                })
            elif tinfo.compatibility_status == CompatibilityStatus.WARNING.value:
                issues.append({
                    "id": f"warning_{tid}",
                    "title": f"Version Warning: {tinfo.name}",
                    "severity": "warning",
                    "description": f"{tinfo.name} version {tinfo.installed_version} differs from recommended {tinfo.recommended_version}.",
                    "suggestion": "Check compatibility details or update if experiencing simulation anomalies."
                })

        # Step 4: Check Python Dependencies
        report(75, "Checking Python dependencies (numpy, scipy, matplotlib, requests)...")
        deps_dict = self.dep_checker.check_all_dependencies()
        deps_data = {}

        for pkg_name, dep in deps_dict.items():
            deps_data[pkg_name] = dep.to_dict()
            if dep.status in ["Missing", "Outdated", "Configuration Error"]:
                issues.append({
                    "id": f"python_dep_{pkg_name}",
                    "title": f"Python Dependency {dep.status}: {pkg_name}",
                    "severity": "critical" if dep.is_required else "warning",
                    "description": f"Package '{pkg_name}' is {dep.status.lower()} (Installed: {dep.installed_version or 'None'}, Required: >={dep.required_version}).",
                    "suggestion": dep.recommendation
                })

        # Step 5: Diagnose Repairs
        report(90, "Evaluating configuration problems and generating safe repair suggestions...")
        repair_proposals: List[RepairProposal] = self.repair_mgr.diagnose_all_issues(tools_dict, deps_dict)
        repairs_data = [p.to_dict() for p in repair_proposals]

        # Step 6: Compute System Readiness Score
        # Must NOT treat Unknown compatibility as confirmed compatibility
        total_items = 0
        passed_items = 0

        # Evaluate required and optional tools
        for tid, tinfo in tools_dict.items():
            total_items += 1
            if tinfo.is_installed and tinfo.compatibility_status in [
                CompatibilityStatus.RECOMMENDED.value,
                CompatibilityStatus.COMPATIBLE.value
            ]:
                passed_items += 1
            elif tinfo.is_installed and tinfo.compatibility_status == CompatibilityStatus.WARNING.value:
                # Partial credit (0.75) for working tool with version warning
                passed_items += 0.75

        # Evaluate python dependencies
        for pkg_name, dep in deps_dict.items():
            total_items += 1
            if dep.status == "Installed":
                passed_items += 1

        readiness_score = (passed_items / total_items * 100.0) if total_items > 0 else 0.0

        duration = time.time() - start_time
        report(100, f"Scan complete ({len(issues)} issues found). Readiness: {readiness_score:.1f}%")

        return ScanReport(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            target_esim_release=release,
            os_info={
                "os_type": os_info.os_type,
                "os_release": os_info.os_release,
                "os_version": os_info.os_version,
                "distro_name": os_info.distro_name,
                "distro_version": os_info.distro_version,
                "architecture": os_info.architecture,
                "package_manager": os_info.package_manager,
                "available_package_managers": os_info.available_package_managers,
                "is_supported": os_info.is_supported
            },
            tools=tools_data,
            python_dependencies=deps_data,
            issues=issues,
            recommended_repairs=repairs_data,
            readiness_score=round(readiness_score, 1),
            total_checks=total_items,
            passed_checks=int(passed_items),
            duration_seconds=round(duration, 2)
        )
