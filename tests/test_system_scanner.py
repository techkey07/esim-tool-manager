"""Unit tests for One-Click System Scan and Readiness Score calculation."""

from unittest.mock import patch
from core.system_scanner import SystemScanner, ScanReport
from core.tool_detector import ToolInfo
from core.dependency_checker import DependencyStatus


def test_system_scanner_full_run():
    scanner = SystemScanner()
    progress_updates = []

    def on_progress(pct, msg):
        progress_updates.append((pct, msg))

    report = scanner.scan(progress_callback=on_progress, target_release="eSim v2.4")

    assert isinstance(report, ScanReport)
    assert report.target_esim_release == "eSim v2.4"
    assert report.readiness_score >= 0.0 and report.readiness_score <= 100.0
    assert len(progress_updates) >= 4
    assert progress_updates[-1][0] == 100

    # Test report export
    text_out = report.export_text()
    assert "eSim AUTOMATED TOOL MANAGER - SYSTEM SCAN REPORT" in text_out
    assert "TOOL STATUS OVERVIEW:" in text_out

    json_out = report.export_json()
    assert "readiness_score" in json_out


def test_system_scanner_readiness_score_does_not_treat_unknown_as_compatible():
    """Verify safety rule: Unknown compatibility must not be counted as compatible."""
    scanner = SystemScanner()

    mock_tools = {
        "tool_a": ToolInfo(
            tool_id="tool_a",
            name="Tool A",
            category="EDA",
            description="",
            is_installed=True,
            installed_version="1.0",
            executable_path="C:\\bin\\tool_a.exe",
            is_in_path=True,
            status="Installed",
            compatibility_status="Unknown"  # UNKNOWN compatibility
        )
    }

    mock_deps = {
        "pkg_a": DependencyStatus(
            name="pkg_a",
            dep_type="python_package",
            status="Missing",
            installed_version=None,
            required_version="1.0",
            description="",
            recommendation="",
            can_auto_install=True
        )
    }

    with patch.object(scanner.tool_detector, "detect_all", return_value=mock_tools), \
         patch.object(scanner.dep_checker, "check_all_dependencies", return_value=mock_deps):
        
        rep = scanner.scan(target_release="eSim v2.4")
        # Tool A has Unknown compatibility and pkg_a is Missing, so readiness score must be 0%
        assert rep.readiness_score == 0.0
