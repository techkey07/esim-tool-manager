"""Unit tests for Automatic Repair System and safety constraints."""

import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from core.repair_manager import RepairManager, RepairProposal, RepairResult
from core.configuration_manager import ConfigurationManager
from core.tool_detector import ToolInfo
from core.dependency_checker import DependencyStatus


def test_repair_manager_diagnose_misconfigured_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        rm = RepairManager(config_manager=cfg)

        fake_tools = {
            "ngspice": ToolInfo(
                tool_id="ngspice",
                name="Ngspice",
                category="Simulator",
                description="",
                is_installed=True,
                installed_version="42",
                executable_path="C:\\Spice64\\bin\\ngspice.exe",
                is_in_path=False,
                status="Misconfigured"
            )
        }

        proposals = rm.diagnose_all_issues(tools_dict=fake_tools, deps_dict={})
        assert len(proposals) >= 1
        prop = proposals[0]
        assert prop.action_type == "configure_path"
        assert prop.target_item == "ngspice"
        assert prop.can_auto_repair is True


def test_repair_manager_requires_user_confirmation():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        rm = RepairManager(config_manager=cfg)

        prop = RepairProposal(
            repair_id="test_repair",
            title="Test",
            problem_description="Test problem",
            suggested_solution="Fix it",
            changes_preview="No change",
            severity="info",
            action_type="configure_path",
            target_item="ngspice",
            target_data={"executable_path": "C:\\fake\\ngspice.exe"}
        )

        # Executing without user confirmation must fail safely
        res = rm.execute_repair(prop, user_confirmed=False)
        assert res.success is False
        assert "User confirmation is required" in res.message


def test_repair_manager_execute_configure_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        rm = RepairManager(config_manager=cfg)

        # Create a real dummy executable file in tmpdir
        dummy_exe = Path(tmpdir) / "dummy_ngspice.exe"
        dummy_exe.write_text("dummy binary")

        prop = RepairProposal(
            repair_id="test_repair",
            title="Register Dummy Ngspice",
            problem_description="Path not registered",
            suggested_solution="Register path",
            changes_preview="Update settings",
            severity="warning",
            action_type="configure_path",
            target_item="ngspice",
            target_data={"executable_path": str(dummy_exe)}
        )

        with patch.object(rm.tool_detector, "detect_tool") as mock_dt:
            mock_dt.return_value = ToolInfo(
                tool_id="ngspice",
                name="Ngspice",
                category="Simulator",
                description="",
                is_installed=True,
                installed_version="42",
                executable_path=str(dummy_exe),
                is_in_path=False,
                status="Installed"
            )
            res = rm.execute_repair(prop, user_confirmed=True)
            assert res.success is True
            assert res.verified is True
            assert cfg.get_custom_tool_path("ngspice") == str(dummy_exe)


def test_repair_manager_execute_install_python_package():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        rm = RepairManager(config_manager=cfg)

        prop = RepairProposal(
            repair_id="install_python_numpy",
            title="Install Missing Python Package 'numpy'",
            problem_description="Missing numpy",
            suggested_solution="Run pip install",
            changes_preview="pip install numpy>=1.20.0",
            severity="high",
            action_type="install_python_package",
            target_item="numpy",
            target_data={"min_version": "1.20.0"}
        )

        mock_status = DependencyStatus(
            name="numpy",
            dep_type="python_package",
            status="Installed",
            installed_version="1.24.0",
            required_version="1.20.0",
            description="",
            recommendation="",
            can_auto_install=False
        )

        with patch.object(rm.dep_checker, "install_python_package", return_value=True) as mock_install, \
             patch.object(rm.dep_checker, "check_python_package", return_value=mock_status):
            res = rm.execute_repair(prop, user_confirmed=True)
            assert res.success is True
            assert res.verified is True
            assert mock_install.called
            assert "successfully installed" in res.message.lower()
