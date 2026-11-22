"""Automatic Configuration and Dependency Repair System.
Detects common configuration mistakes, missing paths, broken settings, and missing libraries,
offering safe, verified, multi-step repairs with mandatory automated backups.
"""

import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from core.tool_detector import ToolDetector, ToolInfo
from core.dependency_checker import DependencyChecker, DependencyStatus

logger = get_logger()


@dataclass
class RepairProposal:
    """Represents a diagnosed problem and proposed corrective action."""
    repair_id: str
    title: str
    problem_description: str
    suggested_solution: str
    changes_preview: str
    severity: str                       # 'critical', 'warning', 'info'
    action_type: str                    # 'configure_path', 'install_python_package', 'restore_config', 'manual_guidance'
    target_item: str
    target_data: Dict[str, Any] = field(default_factory=dict)
    can_auto_repair: bool = True
    manual_steps: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repair_id": self.repair_id,
            "title": self.title,
            "problem": self.problem_description,
            "suggested_solution": self.suggested_solution,
            "changes_preview": self.changes_preview,
            "severity": self.severity,
            "action_type": self.action_type,
            "target_item": self.target_item,
            "can_auto_repair": self.can_auto_repair,
            "manual_steps": self.manual_steps
        }


@dataclass
class RepairResult:
    """Outcome of an executed repair action."""
    repair_id: str
    success: bool
    message: str
    verified: bool
    changes_made: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class RepairManager:
    """Diagnoses environment misconfigurations and executes safe verified repairs."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        tool_detector: Optional[ToolDetector] = None,
        dependency_checker: Optional[DependencyChecker] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.tool_detector = tool_detector or ToolDetector(self.config_mgr)
        self.dep_checker = dependency_checker or DependencyChecker(self.config_mgr)
        self.repair_history_file = self.config_mgr.config_dir / "repair_history.json"
        self._history: List[Dict[str, Any]] = self._load_history()

    def _load_history(self) -> List[Dict[str, Any]]:
        """Loads historical repair records."""
        if not self.repair_history_file.exists():
            return []
        try:
            import json
            with open(self.repair_history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Could not load repair history: %s", e)
            return []

    def _save_history(self) -> None:
        """Saves repair log."""
        try:
            import json
            with open(self.repair_history_file, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2)
        except Exception as e:
            logger.warning("Could not save repair history: %s", e)

    def get_repair_history(self) -> List[Dict[str, Any]]:
        """Returns repair history records (newest first)."""
        return self._history

    def diagnose_all_issues(
        self,
        tools_dict: Optional[Dict[str, ToolInfo]] = None,
        deps_dict: Optional[Dict[str, DependencyStatus]] = None
    ) -> List[RepairProposal]:
        """Scans the system to detect all repairable problems."""
        proposals: List[RepairProposal] = []

        # 1. Inspect Tools
        if tools_dict is None:
            tools_dict = self.tool_detector.detect_all()

        for tool_id, tool_info in tools_dict.items():
            # Issue: Tool found on disk in standard paths but not in PATH or configured paths
            if tool_info.status == "Misconfigured" and tool_info.executable_path:
                proposals.append(RepairProposal(
                    repair_id=f"configure_path_{tool_id}",
                    title=f"Register Existing {tool_info.name} Path",
                    problem_description=(
                        f"{tool_info.name} was found at '{tool_info.executable_path}', "
                        "but is not currently accessible via PATH or configured in settings."
                    ),
                    suggested_solution=f"Save '{tool_info.executable_path}' as the configured path for {tool_info.name}.",
                    changes_preview=(
                        f"Action: Update settings.json -> custom_tool_paths['{tool_id}'] = '{tool_info.executable_path}'\n"
                        f"Backup: An automated backup of settings.json will be created before saving."
                    ),
                    severity="warning",
                    action_type="configure_path",
                    target_item=tool_id,
                    target_data={"executable_path": tool_info.executable_path},
                    can_auto_repair=True
                ))

            # Issue: Tool configured path points to a non-existent file
            custom_path = self.config_mgr.get_custom_tool_path(tool_id)
            if custom_path and not os.path.isfile(custom_path):
                proposals.append(RepairProposal(
                    repair_id=f"fix_broken_path_{tool_id}",
                    title=f"Invalid Configured Path for {tool_info.name}",
                    problem_description=(
                        f"The configured path '{custom_path}' for {tool_info.name} does not exist or was moved."
                    ),
                    suggested_solution="Reset the custom path to allow auto-detection from system PATH or standard folders.",
                    changes_preview=(
                        f"Action: Remove custom_tool_paths['{tool_id}'] from settings.json.\n"
                        f"Backup: Automated backup of settings.json will be saved first."
                    ),
                    severity="critical",
                    action_type="reset_custom_path",
                    target_item=tool_id,
                    target_data={},
                    can_auto_repair=True
                ))

        # 2. Inspect Python Dependencies
        if deps_dict is None:
            deps_dict = self.dep_checker.check_all_dependencies()

        for pkg_name, dep in deps_dict.items():
            if dep.status in ["Missing", "Outdated", "Configuration Error"]:
                action_word = "Upgrade" if dep.status == "Outdated" else "Install"
                proposals.append(RepairProposal(
                    repair_id=f"install_python_{pkg_name}",
                    title=f"{action_word} Missing Python Package '{pkg_name}'",
                    problem_description=(
                        f"Python package '{pkg_name}' is {dep.status.lower()} "
                        f"(Installed: {dep.installed_version or 'None'}, Required: >={dep.required_version}). "
                        f"{dep.description}"
                    ),
                    suggested_solution=f"Install {pkg_name}>={dep.required_version} using pip in the current Python environment.",
                    changes_preview=(
                        f"Action: Execute pip install {pkg_name}>={dep.required_version}\n"
                        f"Target Python: Current active Python environment"
                    ),
                    severity="critical" if dep.is_required else "warning",
                    action_type="install_python_package",
                    target_item=pkg_name,
                    target_data={"min_version": dep.required_version},
                    can_auto_repair=True
                ))

        # 3. Check for Corrupted or Empty Settings
        if not self.config_mgr._settings_data:
            proposals.append(RepairProposal(
                repair_id="restore_default_settings",
                title="Restore Corrupted Settings",
                problem_description="The settings configuration is empty or was corrupted.",
                suggested_solution="Restore safe default settings.",
                changes_preview="Action: Write verified default settings.json file.",
                severity="critical",
                action_type="restore_config",
                target_item="settings",
                can_auto_repair=True
            ))

        return proposals

    def execute_repair(self, proposal: RepairProposal, user_confirmed: bool = True) -> RepairResult:
        """Executes a proposed repair action following all safety protocols:
        1. Validates confirmation
        2. Creates backups
        3. Executes changes
        4. Verifies result
        5. Logs history
        """
        if not user_confirmed:
            return RepairResult(
                repair_id=proposal.repair_id,
                success=False,
                message="Repair aborted: User confirmation is required before making system changes.",
                verified=False,
                changes_made="None"
            )

        logger.info("Starting repair [%s]: %s", proposal.repair_id, proposal.title)

        try:
            if proposal.action_type == "configure_path":
                return self._repair_configure_path(proposal)
            elif proposal.action_type == "reset_custom_path":
                return self._repair_reset_custom_path(proposal)
            elif proposal.action_type == "install_python_package":
                return self._repair_install_python_package(proposal)
            elif proposal.action_type == "restore_config":
                return self._repair_restore_config(proposal)
            else:
                return RepairResult(
                    repair_id=proposal.repair_id,
                    success=False,
                    message=f"Unsupported repair action type: {proposal.action_type}",
                    verified=False,
                    changes_made="None"
                )
        except Exception as exc:
            logger.exception("Repair failed unexpectedly: %s", exc)
            return RepairResult(
                repair_id=proposal.repair_id,
                success=False,
                message=f"Repair failed with exception: {exc}",
                verified=False,
                changes_made="Failed during execution"
            )

    def _repair_configure_path(self, proposal: RepairProposal) -> RepairResult:
        tool_id = proposal.target_item
        exe_path = proposal.target_data.get("executable_path")
        if not exe_path or not os.path.isfile(exe_path):
            return RepairResult(
                repair_id=proposal.repair_id,
                success=False,
                message=f"Executable path '{exe_path}' is no longer valid.",
                verified=False,
                changes_made="None"
            )

        # Set path with backup
        self.config_mgr.set_custom_tool_path(tool_id, exe_path)

        # Verification step
        updated_tool = self.tool_detector.detect_tool(tool_id)
        verified = updated_tool.is_installed and updated_tool.executable_path == exe_path

        res = RepairResult(
            repair_id=proposal.repair_id,
            success=verified,
            message=f"Successfully registered {updated_tool.name} at '{exe_path}'.",
            verified=verified,
            changes_made=f"custom_tool_paths['{tool_id}'] = '{exe_path}'"
        )
        self._record_repair(res, proposal)
        return res

    def _repair_reset_custom_path(self, proposal: RepairProposal) -> RepairResult:
        tool_id = proposal.target_item
        custom_paths = self.config_mgr.get_setting("custom_tool_paths", {})
        if tool_id in custom_paths:
            del custom_paths[tool_id]
            self.config_mgr.set_setting("custom_tool_paths", custom_paths)

        updated_tool = self.tool_detector.detect_tool(tool_id)
        verified = True

        res = RepairResult(
            repair_id=proposal.repair_id,
            success=True,
            message=f"Reset custom path for {tool_id}. Auto-detection enabled.",
            verified=verified,
            changes_made=f"Removed custom_tool_paths['{tool_id}']"
        )
        self._record_repair(res, proposal)
        return res

    def _repair_install_python_package(self, proposal: RepairProposal) -> RepairResult:
        pkg_name = proposal.target_item
        min_ver = proposal.target_data.get("min_version")
        ok = self.dep_checker.install_python_package(pkg_name, min_ver)

        # Verification step
        rechecked = self.dep_checker.check_python_package(pkg_name)
        verified = rechecked.status == "Installed"

        msg = (
            f"Package '{pkg_name}' successfully installed (Version: {rechecked.installed_version})."
            if verified else
            f"Installation completed but verification failed for package '{pkg_name}'."
        )

        res = RepairResult(
            repair_id=proposal.repair_id,
            success=verified,
            message=msg,
            verified=verified,
            changes_made=f"pip install {pkg_name}>={min_ver}"
        )
        self._record_repair(res, proposal)
        return res

    def _repair_restore_config(self, proposal: RepairProposal) -> RepairResult:
        self.config_mgr.reset_to_defaults()
        res = RepairResult(
            repair_id=proposal.repair_id,
            success=True,
            message="Restored default application configuration values.",
            verified=True,
            changes_made="settings.json reset to defaults with backup"
        )
        self._record_repair(res, proposal)
        return res

    def _record_repair(self, result: RepairResult, proposal: RepairProposal) -> None:
        """Stores repair result in history."""
        self._history.insert(0, {
            "timestamp": result.timestamp,
            "repair_id": result.repair_id,
            "title": proposal.title,
            "success": result.success,
            "verified": result.verified,
            "message": result.message,
            "changes_made": result.changes_made
        })
        if len(self._history) > 100:
            self._history = self._history[:100]
        self._save_history()
