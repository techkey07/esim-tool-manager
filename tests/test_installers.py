"""Unit tests for Windows and Linux installers and installation management."""

import pytest
from unittest.mock import patch, MagicMock
from core.installation_manager import InstallationManager
from core.update_manager import UpdateManager
from installers.windows_installer import WindowsInstaller
from installers.linux_installer import LinuxInstaller
from installers.base_installer import ValidationResult, InstallResult
from core.tool_detector import ToolInfo
from utils.command_runner import CommandResult


def test_pre_install_validation_network_failure():
    installer = WindowsInstaller()
    with patch.object(installer, "_check_network", return_value=False):
        val = installer.validate_pre_install("ngspice", {"required_disk_gb": 1.0})
        assert val.valid is False
        assert val.network_ok is False
        assert "No internet connection" in val.error_message


def test_pre_install_validation_disk_space_failure():
    installer = WindowsInstaller()
    with patch.object(installer, "_check_network", return_value=True), \
         patch("shutil.disk_usage", return_value=(100*1024**3, 99.5*1024**3, 0.2*1024**3)):
        val = installer.validate_pre_install("kicad", {"required_disk_gb": 5.0})
        assert val.valid is False
        assert val.disk_space_ok is False
        assert "Insufficient disk space" in val.error_message


def test_windows_installer_winget_success():
    installer = WindowsInstaller()
    installer.has_winget = True

    mock_cmd_res = CommandResult(
        command=["winget", "install"],
        returncode=0,
        stdout="Successfully installed\n",
        stderr="",
        duration=1.5
    )

    with patch.object(installer, "validate_pre_install", return_value=ValidationResult(True, True, True, True, 20.0, 1.0)), \
         patch("installers.windows_installer.run_command", return_value=mock_cmd_res):
        
        tool_data = {
            "name": "KiCad",
            "packages": {"windows": {"winget_id": "KiCad.KiCad"}}
        }
        res = installer.install("kicad", tool_data)
        assert res.success is True
        assert "Successfully installed" in res.message


def test_windows_installer_failure_handling():
    installer = WindowsInstaller()
    installer.has_winget = True

    mock_cmd_res = CommandResult(
        command=["winget", "install"],
        returncode=1,
        stdout="",
        stderr="Package not found or hash mismatch",
        duration=1.0
    )

    with patch.object(installer, "validate_pre_install", return_value=ValidationResult(True, True, True, True, 20.0, 1.0)), \
         patch("installers.windows_installer.run_command", return_value=mock_cmd_res):
        
        tool_data = {
            "name": "KiCad",
            "packages": {"windows": {"winget_id": "KiCad.KiCad"}}
        }
        res = installer.install("kicad", tool_data)
        assert res.success is False
        assert "failed" in res.message.lower()


def test_linux_installer_apt_success():
    installer = LinuxInstaller()
    installer.pkg_manager = "apt"

    mock_cmd_res = CommandResult(
        command=["apt-get", "install", "-y", "ngspice"],
        returncode=0,
        stdout="Setting up ngspice...",
        stderr="",
        duration=2.0
    )

    with patch.object(installer, "validate_pre_install", return_value=ValidationResult(True, True, True, True, 20.0, 1.0)), \
         patch("installers.linux_installer.is_admin_or_root", return_value=True), \
         patch("installers.linux_installer.run_command", return_value=mock_cmd_res):
        
        tool_data = {
            "name": "Ngspice",
            "packages": {"debian": "ngspice"}
        }
        res = installer.install("ngspice", tool_data)
        assert res.success is True
        assert "Successfully installed" in res.message


def test_installation_manager_verifies_after_completion():
    mgr = InstallationManager()

    mock_install_res = InstallResult(
        success=True,
        tool_id="ngspice",
        installed_version=None,
        message="Installed",
        duration_seconds=1.0
    )

    verified_tool = ToolInfo(
        tool_id="ngspice",
        name="Ngspice",
        category="Simulator",
        description="",
        is_installed=True,
        installed_version="42",
        executable_path="C:\\Spice64\\bin\\ngspice.exe",
        is_in_path=True,
        status="Installed",
        compatibility_status="Recommended"
    )

    with patch.object(mgr.installer, "install", return_value=mock_install_res), \
         patch.object(mgr.tool_detector, "detect_tool", return_value=verified_tool):
        
        res = mgr.install_tool("ngspice")
        assert res.success is True
        assert res.verified is True
        assert res.installed_version == "42"
