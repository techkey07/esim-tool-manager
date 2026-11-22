"""Unit tests for Tool Detection with mocking."""

import os
from unittest.mock import patch, MagicMock
from core.tool_detector import ToolDetector, ToolInfo
from utils.command_runner import CommandResult


def test_tool_detector_missing_tool():
    """Validates missing tool detection."""
    detector = ToolDetector()
    with patch("shutil.which", return_value=None), \
         patch("os.path.isfile", return_value=False):
        
        info = detector.detect_tool("ngspice")
        assert info.is_installed is False
        assert info.status == "Missing"
        assert info.executable_path is None


def test_tool_detector_installed_in_path():
    """Validates detection when tool executable is found in system PATH."""
    detector = ToolDetector()
    mock_res = CommandResult(
        command=["ngspice", "--version"],
        returncode=0,
        stdout="ngspice-42 : Circuit level simulation compiler\n",
        stderr="",
        duration=0.1
    )

    with patch("shutil.which", return_value="C:\\Spice64\\bin\\ngspice.exe"), \
         patch("os.path.isfile", return_value=True), \
         patch("core.tool_detector.run_command", return_value=mock_res):
        
        info = detector.detect_tool("ngspice")
        assert info.is_installed is True
        assert info.is_in_path is True
        assert info.status == "Installed"
        assert info.installed_version == "42"
        assert info.compatibility_status == "Recommended"


def test_tool_detector_misconfigured_path():
    """Validates misconfigured status when tool is on disk but not in PATH."""
    detector = ToolDetector()
    mock_res = CommandResult(
        command=["kicad", "--version"],
        returncode=0,
        stdout="kicad 6.0.11\n",
        stderr="",
        duration=0.1
    )

    with patch("shutil.which", return_value=None), \
         patch("os.path.isfile", side_effect=lambda p: "KiCad" in p), \
         patch("core.tool_detector.run_command", return_value=mock_res):
        
        info = detector.detect_tool("kicad")
        assert info.is_installed is True
        assert info.is_in_path is False
        assert info.status == "Misconfigured"
        assert info.installed_version == "6.0.11"
