"""Linux Installer backend supporting APT, DNF, and Pacman."""

import os
import shutil
import time
from typing import Dict, Any, Optional, Callable
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from installers.base_installer import BaseInstaller, InstallResult
from utils.command_runner import run_command, is_admin_or_root

logger = get_logger()


class LinuxInstaller(BaseInstaller):
    """Handles package installation on Linux distributions."""

    def __init__(self, config_manager: Optional[ConfigurationManager] = None):
        super().__init__(config_manager)
        self.pkg_manager = self._detect_pkg_manager()

    def _detect_pkg_manager(self) -> Optional[str]:
        if shutil.which("apt-get"):
            return "apt"
        elif shutil.which("dnf"):
            return "dnf"
        elif shutil.which("pacman"):
            return "pacman"
        return None

    def install(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Installs tool on Linux using the distribution's package manager."""
        start_time = time.time()
        dry_run = self.config_mgr.is_dry_run()

        def report(pct: int, msg: str):
            logger.info("[%s Linux install %d%%]: %s", tool_id, pct, msg)
            if progress_callback:
                progress_callback(pct, msg)

        report(10, f"Validating Linux requirements for {tool_data.get('name', tool_id)}...")
        val = self.validate_pre_install(tool_id, tool_data)
        if not val.valid and not dry_run:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"Validation failed: {val.error_message}",
                duration_seconds=time.time() - start_time,
                error=val.error_message
            )

        if not self.pkg_manager:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message="No supported Linux package manager (APT, DNF, Pacman) found on this system.",
                duration_seconds=time.time() - start_time,
                error="Package manager missing"
            )

        packages = tool_data.get("packages", {})
        pkg_key = "debian" if self.pkg_manager == "apt" else self.pkg_manager
        pkg_name = packages.get(pkg_key)

        if not pkg_name:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"No package name mapped for '{tool_id}' on {self.pkg_manager}.",
                duration_seconds=time.time() - start_time,
                error="No package mapping"
            )

        is_root = is_admin_or_root()
        cmd = []

        if self.pkg_manager == "apt":
            base_cmd = ["apt-get", "install", "-y", pkg_name]
        elif self.pkg_manager == "dnf":
            base_cmd = ["dnf", "install", "-y", pkg_name]
        elif self.pkg_manager == "pacman":
            base_cmd = ["pacman", "-S", "--noconfirm", pkg_name]
        else:
            base_cmd = ["apt-get", "install", "-y", pkg_name]

        if not is_root and not dry_run:
            # Check for pkexec (graphical sudo)
            if shutil.which("pkexec"):
                cmd = ["pkexec"] + base_cmd
            else:
                return InstallResult(
                    success=False,
                    tool_id=tool_id,
                    installed_version=None,
                    message=(
                        f"Root/sudo privileges required to install '{pkg_name}'. "
                        f"Please execute in terminal: sudo {' '.join(base_cmd)}"
                    ),
                    duration_seconds=time.time() - start_time,
                    error="Elevation required"
                )
        else:
            cmd = base_cmd

        report(40, f"Executing: {' '.join(cmd)}...")
        result = run_command(cmd, timeout=300, dry_run=dry_run)

        if result.success:
            report(90, f"Installation of '{pkg_name}' finished.")
            return InstallResult(
                success=True,
                tool_id=tool_id,
                installed_version=None,
                message=f"Successfully installed '{pkg_name}' via {self.pkg_manager}.",
                duration_seconds=time.time() - start_time
            )
        else:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"Package installation failed: {result.stderr or result.error}",
                duration_seconds=time.time() - start_time,
                error=result.stderr or result.error
            )

    def update(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Updates tool on Linux."""
        return self.install(tool_id, tool_data, progress_callback)
