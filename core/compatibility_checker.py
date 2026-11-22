"""Compatibility Validation System to protect against incompatible software versions."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from utils.version_utils import parse_version, compare_versions, is_version_in_range

logger = get_logger()


class CompatibilityStatus(str, Enum):
    RECOMMENDED = "Recommended"
    COMPATIBLE = "Compatible"
    WARNING = "Warning"
    INCOMPATIBLE = "Incompatible"
    UNKNOWN = "Unknown"


@dataclass
class CompatibilityResult:
    """Detailed result of compatibility verification."""
    tool_id: str
    target_release: str
    installed_version: Optional[str]
    recommended_version: str
    minimum_version: str
    maximum_version: str
    status: CompatibilityStatus
    message: str
    can_proceed: bool
    notes: str = ""

    def is_acceptable(self) -> bool:
        return self.status in [CompatibilityStatus.RECOMMENDED, CompatibilityStatus.COMPATIBLE]


class CompatibilityChecker:
    """Checks and enforces version compatibility against the eSim release matrix."""

    def __init__(self, config_manager: Optional[ConfigurationManager] = None):
        self.config_mgr = config_manager or ConfigurationManager()

    def check_tool_compatibility(
        self,
        tool_id: str,
        installed_version: Optional[str],
        target_release: Optional[str] = None
    ) -> CompatibilityResult:
        """Validates tool compatibility against the specified (or currently configured) eSim release."""
        if not target_release:
            target_release = self.config_mgr.get_selected_esim_release()

        compat_matrix = self.config_mgr.get_compatibility_for_release(target_release)
        tool_compat = compat_matrix.get(tool_id)

        # If tool or target release is not in compatibility database, return Unknown
        if not tool_compat:
            return CompatibilityResult(
                tool_id=tool_id,
                target_release=target_release,
                installed_version=installed_version,
                recommended_version="N/A",
                minimum_version="N/A",
                maximum_version="N/A",
                status=CompatibilityStatus.UNKNOWN,
                message=f"No verified compatibility information found for '{tool_id}' in {target_release}.",
                can_proceed=True,
                notes="Compatibility cannot be determined. Exercise caution."
            )

        min_ver = tool_compat.get("minimum_version", "")
        max_ver = tool_compat.get("maximum_version", "")
        rec_ver = tool_compat.get("recommended_version", "")
        supported_range = tool_compat.get("supported_range", "")
        notes = tool_compat.get("notes", "")

        if not installed_version:
            return CompatibilityResult(
                tool_id=tool_id,
                target_release=target_release,
                installed_version=None,
                recommended_version=rec_ver,
                minimum_version=min_ver,
                maximum_version=max_ver,
                status=CompatibilityStatus.UNKNOWN,
                message="Tool is not installed or version could not be detected.",
                can_proceed=False,
                notes=notes
            )

        parsed_inst = parse_version(installed_version)
        if parsed_inst is None:
            return CompatibilityResult(
                tool_id=tool_id,
                target_release=target_release,
                installed_version=installed_version,
                recommended_version=rec_ver,
                minimum_version=min_ver,
                maximum_version=max_ver,
                status=CompatibilityStatus.UNKNOWN,
                message=f"Installed version string '{installed_version}' could not be parsed semantically.",
                can_proceed=False,
                notes="Unable to verify version numbers."
            )

        # Check exact recommended match
        parsed_rec = parse_version(rec_ver)
        if parsed_rec and parsed_inst == parsed_rec:
            return CompatibilityResult(
                tool_id=tool_id,
                target_release=target_release,
                installed_version=installed_version,
                recommended_version=rec_ver,
                minimum_version=min_ver,
                maximum_version=max_ver,
                status=CompatibilityStatus.RECOMMENDED,
                message=f"Version {installed_version} matches the verified recommended version for {target_release}.",
                can_proceed=True,
                notes=notes
            )

        # Check supported range
        if supported_range:
            in_range = is_version_in_range(installed_version, supported_range)
        else:
            in_range = True
            parsed_min = parse_version(min_ver)
            parsed_max = parse_version(max_ver)
            if parsed_min and parsed_inst < parsed_min:
                in_range = False
            if parsed_max and parsed_inst > parsed_max:
                in_range = False

        if not in_range:
            parsed_min = parse_version(min_ver)
            is_too_old = parsed_min and parsed_inst < parsed_min
            reason = "below minimum required version" if is_too_old else "exceeds maximum tested version"
            msg = (
                f"Installed version {installed_version} is incompatible with {target_release} ({reason}). "
                f"Supported range: {supported_range or f'>={min_ver},<={max_ver}'}."
            )
            return CompatibilityResult(
                tool_id=tool_id,
                target_release=target_release,
                installed_version=installed_version,
                recommended_version=rec_ver,
                minimum_version=min_ver,
                maximum_version=max_ver,
                status=CompatibilityStatus.INCOMPATIBLE,
                message=msg,
                can_proceed=False,
                notes=notes
            )

        # If in supported range but differs from recommended
        diff_msg = (
            f"Installed version {installed_version} is compatible but differs from recommended version {rec_ver}. "
            f"Minor differences or feature deviations may occur."
        )
        return CompatibilityResult(
            tool_id=tool_id,
            target_release=target_release,
            installed_version=installed_version,
            recommended_version=rec_ver,
            minimum_version=min_ver,
            maximum_version=max_ver,
            status=CompatibilityStatus.WARNING,
            message=diff_msg,
            can_proceed=True,
            notes=notes
        )

    def validate_installation_candidate(
        self,
        tool_id: str,
        target_version: str,
        target_release: Optional[str] = None
    ) -> CompatibilityResult:
        """Evaluates whether an upcoming installation or update target version is safe."""
        return self.check_tool_compatibility(tool_id, target_version, target_release)
