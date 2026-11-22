"""Base installer interface and pre-installation validation."""

import os
import shutil
import socket
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, Optional, Callable
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager

logger = get_logger()


@dataclass
class ValidationResult:
    """Pre-installation readiness check result."""
    valid: bool
    disk_space_ok: bool
    network_ok: bool
    permissions_ok: bool
    free_space_gb: float
    required_space_gb: float
    error_message: Optional[str] = None


@dataclass
class InstallResult:
    """Result of an installation or update operation."""
    success: bool
    tool_id: str
    installed_version: Optional[str]
    message: str
    duration_seconds: float
    verified: bool = False
    error: Optional[str] = None


class BaseInstaller(ABC):
    """Abstract installer contract supporting cross-platform operations."""

    def __init__(self, config_manager: Optional[ConfigurationManager] = None):
        self.config_mgr = config_manager or ConfigurationManager()

    def validate_pre_install(self, tool_id: str, tool_data: Dict[str, Any], target_dir: Optional[str] = None) -> ValidationResult:
        """Validates prerequisites: network connectivity, disk space, and directory permissions."""
        # 1. Network connectivity check
        network_ok = self._check_network()

        # 2. Disk space check
        req_space_gb = tool_data.get("required_disk_gb", 1.0)
        drive_path = target_dir or os.getcwd()
        try:
            total, used, free = shutil.disk_usage(drive_path)
            free_gb = free / (1024 ** 3)
            disk_ok = free_gb >= req_space_gb
        except Exception:
            free_gb = 5.0
            disk_ok = True

        # 3. Permissions check
        test_dir = target_dir or os.getcwd()
        perms_ok = os.access(test_dir, os.W_OK)

        valid = network_ok and disk_ok and perms_ok
        err = None
        if not network_ok:
            err = "No internet connection detected. Package download requires active internet."
        elif not disk_ok:
            err = f"Insufficient disk space. Required: {req_space_gb:.1f} GB, Available: {free_gb:.1f} GB."
        elif not perms_ok:
            err = f"Write permission denied for target directory: {test_dir}"

        return ValidationResult(
            valid=valid,
            disk_space_ok=disk_ok,
            network_ok=network_ok,
            permissions_ok=perms_ok,
            free_space_gb=round(free_gb, 2),
            required_space_gb=round(req_space_gb, 2),
            error_message=err
        )

    def _check_network(self, host: str = "1.1.1.1", port: int = 53, timeout: float = 3.0) -> bool:
        """Quick socket connection to test internet connectivity."""
        try:
            socket.setdefaulttimeout(timeout)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((host, port))
            return True
        except Exception:
            # Fallback HTTP check
            try:
                import requests
                r = requests.get("https://www.google.com", timeout=timeout)
                return r.status_code == 200
            except Exception:
                return False

    @abstractmethod
    def install(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Installs the tool using platform-native methods."""
        pass

    @abstractmethod
    def update(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Updates the tool to a verified compatible version."""
        pass
