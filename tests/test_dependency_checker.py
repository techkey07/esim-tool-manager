"""Unit tests for Dependency Checker."""

from unittest.mock import patch
from core.dependency_checker import DependencyChecker, DependencyStatus


def test_dependency_checker_installed_package():
    checker = DependencyChecker()
    # packaging is installed in our virtual env
    status = checker.check_python_package("packaging")
    assert status.status == "Installed"
    assert status.installed_version is not None
    assert status.can_auto_install is False


def test_dependency_checker_missing_package():
    checker = DependencyChecker()
    with patch("importlib.metadata.version", side_effect=ImportError("Package not found")):
        status = checker.check_python_package("non_existent_fake_package_xyz")
        assert status.status == "Missing"
        assert status.installed_version is None
        assert status.can_auto_install is True


def test_dependency_checker_outdated_package():
    checker = DependencyChecker()
    with patch("importlib.metadata.version", return_value="1.0.0"):
        # If min version is 1.20.0 and installed is 1.0.0
        status = checker.check_python_package("numpy", {"min_version": "1.20.0", "description": "NumPy"})
        assert status.status == "Outdated"
        assert status.installed_version == "1.0.0"


def test_install_python_package_success():
    checker = DependencyChecker()
    mock_res = type("CommandResult", (), {"success": True, "stderr": "", "error": None})()
    with patch("core.dependency_checker.run_command", return_value=mock_res):
        assert checker.install_python_package("packaging", "21.0") is True


def test_install_python_package_failure():
    checker = DependencyChecker()
    mock_res = type("CommandResult", (), {"success": False, "stderr": "Error", "error": "Failed"})()
    with patch("core.dependency_checker.run_command", return_value=mock_res):
        assert checker.install_python_package("fake_pkg", "1.0.0") is False
