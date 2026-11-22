"""GUI initialization and responsiveness tests."""

import pytest
import customtkinter as ctk
from gui.main_window import MainWindow
from core.system_scanner import ScanReport


def test_gui_main_window_lifecycle():
    """Tests that MainWindow can be created, navigated, and destroyed without exceptions."""
    app = MainWindow()
    try:
        # Check title and views
        assert "eSim Automated Tool Manager" in app.title()
        assert "dashboard" in app.views
        assert "tools" in app.views
        assert "dependencies" in app.views
        assert "repair" in app.views
        assert "compatibility" in app.views
        assert "logs" in app.views
        assert "settings" in app.views

        # Test navigation between views
        for view_key in ["tools", "dependencies", "repair", "compatibility", "logs", "settings", "dashboard"]:
            app.navigate_to(view_key)
            assert app.current_view_key == view_key

        # Test report modal display
        fake_report = ScanReport(
            timestamp="2026-11-23 02:00:00",
            target_esim_release="eSim v2.4",
            os_info={"os_type": "Windows", "architecture": "x64", "package_manager": "winget"},
            tools={},
            python_dependencies={},
            issues=[],
            recommended_repairs=[],
            readiness_score=100.0,
            total_checks=5,
            passed_checks=5,
            duration_seconds=0.5
        )
        app.show_report_modal(fake_report)
        app.update()

    finally:
        app.destroy()
