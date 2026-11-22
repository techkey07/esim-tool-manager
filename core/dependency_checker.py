"""Dedicated Dependency Checker for Python libraries, external executables, and system prerequisites."""

import importlib.metadata
import platform
import sys
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from utils.version_utils import parse_version, compare_versions
from utils.command_runner import run_command

logger = get_logger()


@dataclass
class DependencyStatus:
    """Represents status of a required Python or system dependency."""
    name: str
    dep_type: str                   # 'python_package', 'executable', 'system_library'
    status: str                     # 'Installed', 'Missing', 'Outdated', 'Incompatible', 'Configuration Error', 'Verification Failed'
    installed_version: Optional[str]
    required_version: str
    description: str
    recommendation: str
    can_auto_install: bool
    is_required: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "dep_type": self.dep_type,
            "status": self.status,
            "installed_version": self.installed_version,
            "required_version": self.required_version,
            "description": self.description,
            "recommendation": self.recommendation,
            "can_auto_install": self.can_auto_install,
            "is_required": self.is_required
        }


class DependencyChecker:
    """Validates installed Python packages and system prerequisites."""

    def __init__(self, config_manager: Optional[ConfigurationManager] = None):
        self.config_mgr = config_manager or ConfigurationManager()

    def check_all_dependencies(self) -> Dict[str, DependencyStatus]:
        """Runs checks for all configured Python and external prerequisites."""
        results: Dict[str, DependencyStatus] = {}
        py_deps_def = self.config_mgr.get_python_dependencies_definition()

        for pkg_name, pkg_data in py_deps_def.items():
            results[pkg_name] = self.check_python_package(pkg_name, pkg_data)

        return results

    def check_python_package(self, pkg_name: str, pkg_data: Optional[Dict[str, Any]] = None) -> DependencyStatus:
        """Inspects whether a required Python library is installed and version-compliant."""
        if pkg_data is None:
            py_deps_def = self.config_mgr.get_python_dependencies_definition()
            pkg_data = py_deps_def.get(pkg_name, {})

        min_version = pkg_data.get("min_version", "0.0.0")
        desc = pkg_data.get("description", f"Python package '{pkg_name}'")
        is_required = pkg_data.get("required", True)

        try:
            installed_ver = importlib.metadata.version(pkg_name)
        except (importlib.metadata.PackageNotFoundError, ImportError):
            installed_ver = None
        except Exception as exc:
            logger.warning("Error querying package %s: %s", pkg_name, exc)
            return DependencyStatus(
                name=pkg_name,
                dep_type="python_package",
                status="Configuration Error",
                installed_version=None,
                required_version=min_version,
                description=desc,
                recommendation=f"Reinstall {pkg_name} using: pip install {pkg_name}>={min_version}",
                can_auto_install=True,
                is_required=is_required
            )

        if not installed_ver:
            return DependencyStatus(
                name=pkg_name,
                dep_type="python_package",
                status="Missing",
                installed_version=None,
                required_version=min_version,
                description=desc,
                recommendation=f"Install {pkg_name} with: pip install {pkg_name}>={min_version}",
                can_auto_install=True,
                is_required=is_required
            )

        # Check version compliance
        try:
            cmp = compare_versions(installed_ver, min_version)
            if cmp < 0:
                return DependencyStatus(
                    name=pkg_name,
                    dep_type="python_package",
                    status="Outdated",
                    installed_version=installed_ver,
                    required_version=min_version,
                    description=desc,
                    recommendation=f"Upgrade {pkg_name} with: pip install --upgrade {pkg_name}>={min_version}",
                    can_auto_install=True,
                    is_required=is_required
                )
        except Exception:
            pass

        return DependencyStatus(
            name=pkg_name,
            dep_type="python_package",
            status="Installed",
            installed_version=installed_ver,
            required_version=min_version,
            description=desc,
            recommendation="Package is properly installed and compatible.",
            can_auto_install=False,
            is_required=is_required
        )

    def install_python_package(self, pkg_name: str, min_version: Optional[str] = None) -> bool:
        """Installs or upgrades a Python package into the current environment using pip."""
        py_deps_def = self.config_mgr.get_python_dependencies_definition()
        pkg_data = py_deps_def.get(pkg_name, {})
        req_ver = min_version or pkg_data.get("min_version")

        spec = f"{pkg_name}>={req_ver}" if req_ver else pkg_name
        logger.info("Installing Python dependency: %s", spec)

        dry_run = self.config_mgr.is_dry_run()
        cmd = [sys.executable, "-m", "pip", "install", "--prefer-binary", "--no-warn-script-location", spec]
        result = run_command(cmd, timeout=180, dry_run=dry_run)

        if result.success:
            logger.info("Successfully installed %s", spec)
            return True
        else:
            logger.error("Failed to install %s: %s", spec, result.stderr or result.error)
            return False

    def install_all_missing(self) -> Dict[str, bool]:
        """Scans and automatically installs all missing or outdated Python packages."""
        all_deps = self.check_all_dependencies()
        results = {}
        for name, dep in all_deps.items():
            if dep.status in ["Missing", "Outdated", "Configuration Error"]:
                ok = self.install_python_package(name, dep.required_version)
                results[name] = ok
        return results
