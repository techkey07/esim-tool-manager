"""Unit tests for OS and system detection."""

import pytest
from unittest.mock import patch
from core.os_detector import OSDetector, OSInfo


def test_os_detector_current_machine():
    """Validates that current machine is properly inspected without crashing."""
    os_info = OSDetector.detect()
    assert isinstance(os_info, OSInfo)
    assert os_info.os_type in ["Windows", "Linux", "Darwin"]
    assert os_info.architecture in ["x64", "ARM64", "x86"]
    assert os_info.python_version != ""
    assert isinstance(os_info.available_package_managers, list)


def test_os_detector_mocked_linux_ubuntu():
    """Validates Linux Ubuntu detection logic."""
    with patch("platform.system", return_value="Linux"), \
         patch("platform.release", return_value="6.5.0-35-generic"), \
         patch("platform.version", return_value="#35-Ubuntu SMP"), \
         patch("platform.machine", return_value="x86_64"), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/" + x if x == "apt-get" else None), \
         patch("os.path.exists", side_effect=lambda p: p == "/etc/os-release"), \
         patch("builtins.open", patch_open_os_release("Ubuntu", "24.04")):
        
        info = OSDetector.detect()
        assert info.is_linux is True
        assert info.is_windows is False
        assert info.distro_name == "Ubuntu"
        assert info.distro_version == "24.04"
        assert info.is_ubuntu_debian is True
        assert info.package_manager == "APT"
        assert info.architecture == "x64"


def test_os_detector_mocked_windows():
    """Validates Windows 11 x64 detection logic."""
    with patch("platform.system", return_value="Windows"), \
         patch("platform.release", return_value="11"), \
         patch("platform.version", return_value="10.0.22631"), \
         patch("platform.machine", return_value="AMD64"), \
         patch("shutil.which", side_effect=lambda x: "C:\\Windows\\System32\\winget.exe" if x == "winget" else None):
        
        info = OSDetector.detect()
        assert info.is_windows is True
        assert info.is_linux is False
        assert info.architecture == "x64"
        assert info.package_manager == "winget"
        assert info.is_supported is True


def patch_open_os_release(name: str, version_id: str):
    """Helper to mock /etc/os-release file reading."""
    from unittest.mock import mock_open
    content = f'NAME="{name}"\nVERSION_ID="{version_id}"\nID=ubuntu\n'
    return mock_open(read_data=content)
