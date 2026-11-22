"""Operating System and System Architecture Detection for eSim Tool Manager."""

import os
import platform
import shutil
import sys
from dataclasses import dataclass, field
from typing import List, Optional
from core.logger import get_logger

logger = get_logger()


@dataclass
class OSInfo:
    """Encapsulates detected operating system details."""
    os_type: str                   # 'Windows', 'Linux', 'Darwin', 'Unknown'
    os_release: str                # e.g. '10', '11', '6.5.0-35-generic'
    os_version: str                # Full OS version string
    architecture: str              # 'x64', 'ARM64', 'x86'
    distro_name: str = ""          # e.g. 'Ubuntu', 'Debian', 'Fedora', 'Arch'
    distro_version: str = ""       # e.g. '24.04', '22.04'
    package_manager: str = ""      # Primary package manager, e.g. 'winget', 'apt', 'dnf', 'pacman'
    available_package_managers: List[str] = field(default_factory=list)
    python_version: str = field(default_factory=lambda: sys.version.split()[0])
    is_64bit: bool = True

    @property
    def is_windows(self) -> bool:
        return self.os_type == "Windows"

    @property
    def is_linux(self) -> bool:
        return self.os_type == "Linux"

    @property
    def is_ubuntu_debian(self) -> bool:
        return self.is_linux and self.distro_name.lower() in ["ubuntu", "debian", "linuxmint", "pop"]

    @property
    def is_fedora_rhel(self) -> bool:
        return self.is_linux and self.distro_name.lower() in ["fedora", "rhel", "centos", "rocky"]

    @property
    def is_arch(self) -> bool:
        return self.is_linux and self.distro_name.lower() in ["arch", "manjaro"]

    @property
    def is_supported(self) -> bool:
        """eSim Automated Tool Manager supports Windows and Linux."""
        return self.is_windows or self.is_linux

    def summary(self) -> str:
        """Returns a concise description for display."""
        if self.is_windows:
            return f"Windows {self.os_release} ({self.architecture})"
        elif self.is_linux:
            distro = f"{self.distro_name} {self.distro_version}".strip() or "Linux"
            return f"{distro} ({self.architecture})"
        return f"{self.os_type} ({self.architecture})"


class OSDetector:
    """Detects operating system environment, architecture, and package managers."""

    @staticmethod
    def detect() -> OSInfo:
        """Performs full environment inspection."""
        raw_system = platform.system()
        os_release = platform.release()
        os_version = platform.version()
        machine = platform.machine().lower()

        # Normalize architecture
        if machine in ["amd64", "x86_64", "x64"]:
            architecture = "x64"
            is_64bit = True
        elif machine in ["arm64", "aarch64"]:
            architecture = "ARM64"
            is_64bit = True
        elif machine in ["i386", "i686", "x86"]:
            architecture = "x86"
            is_64bit = False
        else:
            architecture = machine
            is_64bit = sys.maxsize > 2**32

        distro_name = ""
        distro_version = ""

        if raw_system == "Linux":
            distro_name, distro_version = OSDetector._detect_linux_distro()

        # Detect package managers
        avail_pkg_mgrs = OSDetector._detect_package_managers(raw_system)
        primary_pkg_mgr = avail_pkg_mgrs[0] if avail_pkg_mgrs else "None"

        os_info = OSInfo(
            os_type=raw_system,
            os_release=os_release,
            os_version=os_version,
            architecture=architecture,
            distro_name=distro_name,
            distro_version=distro_version,
            package_manager=primary_pkg_mgr,
            available_package_managers=avail_pkg_mgrs,
            is_64bit=is_64bit
        )

        logger.info("Detected OS: %s | PkgMgr: %s | Arch: %s", os_info.summary(), primary_pkg_mgr, architecture)
        return os_info

    @staticmethod
    def _detect_linux_distro() -> tuple:
        """Reads /etc/os-release or /etc/lsb-release to identify Linux distribution."""
        distro_name = "Linux"
        distro_version = ""

        # Try /etc/os-release first (standard across modern Linux)
        if os.path.exists("/etc/os-release"):
            try:
                with open("/etc/os-release", "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("NAME="):
                            distro_name = line.split("=", 1)[1].strip('"\'')
                        elif line.startswith("VERSION_ID="):
                            distro_version = line.split("=", 1)[1].strip('"\'')
                return distro_name, distro_version
            except Exception as e:
                logger.debug("Failed reading /etc/os-release: %s", e)

        # Fallback to platform.freedesktop_os_release if available
        if hasattr(platform, "freedesktop_os_release"):
            try:
                os_rel = platform.freedesktop_os_release()
                return os_rel.get("NAME", "Linux"), os_rel.get("VERSION_ID", "")
            except Exception:
                pass

        return distro_name, distro_version

    @staticmethod
    def _detect_package_managers(os_type: str) -> List[str]:
        """Identifies installed package managers in PATH."""
        managers = []
        if os_type == "Windows":
            candidates = [("winget", "winget"), ("choco", "Chocolatey"), ("scoop", "Scoop")]
        elif os_type == "Linux":
            candidates = [("apt-get", "APT"), ("dnf", "DNF"), ("pacman", "Pacman"), ("zypper", "Zypper")]
        else:
            candidates = [("brew", "Homebrew")]

        for bin_name, label in candidates:
            if shutil.which(bin_name) is not None:
                managers.append(label)

        return managers
