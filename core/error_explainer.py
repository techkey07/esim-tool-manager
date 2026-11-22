"""Centralized Beginner-Friendly Error Explanation System.
Translates technical errors into structured, plain-language guidance.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class ExplainedError:
    """Structured, beginner-friendly error presentation."""
    error_code: str
    title: str
    what_happened: str
    why_it_happened: str
    how_to_fix: List[str]
    suggested_actions: List[str]
    technical_details: str = ""
    can_auto_fix: bool = False
    context_data: Dict[str, Any] = field(default_factory=dict)

    def to_formatted_text(self) -> str:
        """Formats the error into a multi-line human-readable summary."""
        fix_lines = "\n".join(f"  • {step}" for step in self.how_to_fix)
        action_lines = "\n".join(f"  [{i+1}] {act}" for i, act in enumerate(self.suggested_actions))
        return (
            f"=== {self.title} ===\n\n"
            f"WHAT HAPPENED:\n{self.what_happened}\n\n"
            f"WHY IT HAPPENED:\n{self.why_it_happened}\n\n"
            f"HOW YOU CAN FIX IT:\n{fix_lines}\n\n"
            f"SUGGESTED ACTIONS:\n{action_lines}\n"
        )


class ErrorExplainer:
    """Central explanation registry mapping technical errors to simple human solutions."""

    @staticmethod
    def explain(
        error_code_or_key: str,
        technical_msg: str = "",
        context: Optional[Dict[str, Any]] = None
    ) -> ExplainedError:
        """Translates an error code, exception, or command output into an ExplainedError."""
        context = context or {}
        tool_name = context.get("tool_name", "The tool")
        target_version = context.get("target_version", "")
        installed_version = context.get("installed_version", "")
        key = error_code_or_key.upper()

        # Deduce key from technical message if key is generic
        if key in ["EXCEPTION", "ERROR", "UNKNOWN"]:
            low = technical_msg.lower()
            if "not found" in low or "filenotfound" in low or "127" in low:
                key = "EXEC_NOT_FOUND"
            elif "permission" in low or "access is denied" in low or "126" in low or "eperm" in low:
                key = "PERMISSION_DENIED"
            elif "timed out" in low or "timeout" in low:
                key = "TIMEOUT_EXPIRED"
            elif "network" in low or "connection" in low or "getaddrinfo" in low or "nodename" in low:
                key = "NETWORK_FAILED"
            elif "no space" in low or "disk full" in low:
                key = "DISK_SPACE_LOW"

        if key == "EXEC_NOT_FOUND":
            return ExplainedError(
                error_code="EXEC_NOT_FOUND",
                title=f"{tool_name} Executable Not Found",
                what_happened=f"{tool_name} could not be located in your system PATH or default installation folders.",
                why_it_happened=(
                    f"Either {tool_name} is not installed on this computer, or it was installed into a custom folder "
                    "that is not registered in your operating system's PATH environment variable."
                ),
                how_to_fix=[
                    f"Use the 'Install' button in Tool Manager to install {tool_name} automatically.",
                    f"If you already installed {tool_name}, click 'Locate Manually' and browse to its executable.",
                    "Run 'Scan My System' to recheck if the path has changed."
                ],
                suggested_actions=[
                    f"Install {tool_name} Now",
                    f"Locate {tool_name} Executable Manually",
                    "Scan System Again"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        elif key == "PERMISSION_DENIED":
            return ExplainedError(
                error_code="PERMISSION_DENIED",
                title="Sufficient Privileges Not Available",
                what_happened="The application does not have administrative permissions to modify system files or install software.",
                why_it_happened=(
                    "System directories (such as 'C:\\Program Files' on Windows or '/usr/bin' on Linux) "
                    "require administrator/root privileges to write or update software."
                ),
                how_to_fix=[
                    "On Windows: Right-click the application or terminal and select 'Run as Administrator'.",
                    "On Linux: Launch the application with appropriate privileges or use a user-level directory.",
                    "Ensure your user account has permission to write to the chosen installation path."
                ],
                suggested_actions=[
                    "Retry with Elevated Permissions",
                    "Choose a User-Writable Installation Directory",
                    "Follow Manual Installation Instructions"
                ],
                technical_details=technical_msg,
                can_auto_fix=False,
                context_data=context
            )

        elif key == "VERSION_CONFLICT":
            return ExplainedError(
                error_code="VERSION_CONFLICT",
                title=f"Incompatible Version Detected for {tool_name}",
                what_happened=(
                    f"The installed version of {tool_name} ({installed_version or 'unknown'}) is incompatible "
                    f"with the selected eSim release (recommended: {target_version or 'verified release'})."
                ),
                why_it_happened=(
                    "eSim relies on specific schematic libraries, parser syntax, and netlist structures that change "
                    "between tool releases. Using an unverified newer or older version may cause simulation errors."
                ),
                how_to_fix=[
                    f"Review the compatibility matrix in the Compatibility Center.",
                    f"Install the verified recommended version ({target_version}).",
                    "If you are an advanced user testing new features, you may acknowledge and proceed."
                ],
                suggested_actions=[
                    "Open Compatibility Center",
                    f"Install Recommended Version ({target_version})",
                    "Keep Current Version (At Own Risk)"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        elif key == "NETWORK_FAILED":
            return ExplainedError(
                error_code="NETWORK_FAILED",
                title="Network Connection Failed",
                what_happened="The download or repository update could not be completed.",
                why_it_happened=(
                    "Your computer was unable to establish a stable internet connection to the official package "
                    "repository or download server. This may be caused by offline status, firewall, or proxy."
                ),
                how_to_fix=[
                    "Verify your internet connection and check if you can open web pages in your browser.",
                    "If you are behind a corporate or university proxy/firewall, configure system proxy settings.",
                    "Wait a few moments and click Retry."
                ],
                suggested_actions=[
                    "Retry Download / Connection",
                    "Test Network Connection",
                    "Download Installer Offline Manually"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        elif key == "DISK_SPACE_LOW":
            return ExplainedError(
                error_code="DISK_SPACE_LOW",
                title="Insufficient Disk Space",
                what_happened="There is not enough free storage space on the selected drive to complete the installation.",
                why_it_happened="Large EDA tools like KiCad require several gigabytes of space for libraries, symbols, and binaries.",
                how_to_fix=[
                    "Free up disk space on your primary drive by removing temporary files.",
                    "Select an alternate installation directory located on a drive with sufficient free storage."
                ],
                suggested_actions=[
                    "Choose Different Installation Drive",
                    "Recheck Available Disk Space"
                ],
                technical_details=technical_msg,
                can_auto_fix=False,
                context_data=context
            )

        elif key == "CONFIG_CORRUPT":
            return ExplainedError(
                error_code="CONFIG_CORRUPT",
                title="Configuration File Error",
                what_happened="One or more configuration files were unreadable or contained invalid JSON formatting.",
                why_it_happened="An unexpected system shutdown or manual edit corrupted the JSON file structure.",
                how_to_fix=[
                    "The application can automatically restore safe default settings from an existing backup.",
                    "You can also reset settings using the Reset to Defaults button in Settings."
                ],
                suggested_actions=[
                    "Restore Configuration from Backup",
                    "Reset Settings to Defaults"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        elif key == "TIMEOUT_EXPIRED":
            return ExplainedError(
                error_code="TIMEOUT_EXPIRED",
                title="Operation Timed Out",
                what_happened="The command took longer than the maximum allowed timeout period to complete.",
                why_it_happened="A slow network download, a hanging background process, or an interactive confirmation prompt stalled execution.",
                how_to_fix=[
                    "Retry the operation with a higher timeout threshold.",
                    "Check if another process (like an existing installer) is already running in Task Manager."
                ],
                suggested_actions=[
                    "Retry Operation",
                    "Inspect Active Processes",
                    "View Log Details"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        elif key == "PACKAGE_MANAGER_MISSING":
            return ExplainedError(
                error_code="PACKAGE_MANAGER_MISSING",
                title="Native Package Manager Not Detected",
                what_happened="The recommended system package manager (e.g. winget on Windows or APT on Linux) could not be found.",
                why_it_happened="Your operating system edition may lack App Installer (winget) or the package manager binary is missing from PATH.",
                how_to_fix=[
                    "On Windows 10/11: Install 'App Installer' from the Microsoft Store or use our direct installer fallback.",
                    "On Linux: Ensure standard package management utilities are installed."
                ],
                suggested_actions=[
                    "Use Direct Download Fallback",
                    "View Package Manager Setup Instructions"
                ],
                technical_details=technical_msg,
                can_auto_fix=True,
                context_data=context
            )

        # Generic Fallback
        return ExplainedError(
            error_code="GENERAL_ERROR",
            title="Operation Failed",
            what_happened=f"An unexpected issue occurred while managing {tool_name}.",
            why_it_happened="The system command or internal process encountered an unhandled error condition.",
            how_to_fix=[
                "Check the activity logs in the Log Center for technical diagnostic details.",
                "Verify system requirements and retry the operation.",
                "Scan your system to refresh tool status."
            ],
            suggested_actions=[
                "Retry Operation",
                "View Technical Logs",
                "Scan My System"
            ],
            technical_details=technical_msg,
            can_auto_fix=False,
            context_data=context
        )
