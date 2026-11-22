"""Windows Installer backend supporting Winget and verified official archive downloads."""

import os
import shutil
import time
import zipfile
from pathlib import Path
from typing import Dict, Any, Optional, Callable
import requests
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from installers.base_installer import BaseInstaller, InstallResult
from utils.command_runner import run_command

logger = get_logger()


class WindowsInstaller(BaseInstaller):
    """Handles tool installation on Windows via Winget and official standalone distributions."""

    def __init__(self, config_manager: Optional[ConfigurationManager] = None):
        super().__init__(config_manager)
        self.has_winget = shutil.which("winget") is not None

    def install(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Installs tool on Windows using Winget or direct archive fallback."""
        start_time = time.time()
        dry_run = self.config_mgr.is_dry_run()

        def report(pct: int, msg: str):
            logger.info("[%s install %d%%]: %s", tool_id, pct, msg)
            if progress_callback:
                progress_callback(pct, msg)

        report(5, f"Validating installation requirements for {tool_data.get('name', tool_id)}...")
        val = self.validate_pre_install(tool_id, tool_data)
        if not val.valid and not dry_run:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"Pre-installation validation failed: {val.error_message}",
                duration_seconds=time.time() - start_time,
                error=val.error_message
            )

        pkg_info = tool_data.get("packages", {}).get("windows", {})
        winget_id = pkg_info.get("winget_id")
        fallback_url = pkg_info.get("fallback_download_url")

        # Method A: Winget
        if self.has_winget and winget_id:
            report(20, f"Running Winget package installation for '{winget_id}'...")
            cmd = [
                "winget", "install",
                "--id", winget_id,
                "--silent",
                "--accept-package-agreements",
                "--accept-source-agreements"
            ]
            result = run_command(cmd, timeout=300, dry_run=dry_run)
            # Exit code 0 is success, 3010 is restart required
            if result.returncode in [0, 3010]:
                report(90, "Winget installation completed successfully.")
                return InstallResult(
                    success=True,
                    tool_id=tool_id,
                    installed_version=None,  # Will be verified by manager
                    message=f"Successfully installed {tool_data.get('name', tool_id)} via Winget.",
                    duration_seconds=time.time() - start_time
                )
            else:
                logger.warning("Winget install exited with code %d: %s", result.returncode, result.stderr)
                if not fallback_url:
                    return InstallResult(
                        success=False,
                        tool_id=tool_id,
                        installed_version=None,
                        message=f"Winget installation failed (exit code {result.returncode}). {result.stderr.strip()}",
                        duration_seconds=time.time() - start_time,
                        error=result.stderr or result.error
                    )

        # Method B: Fallback Download & Unpack (e.g. for standalone Ngspice zip)
        if fallback_url:
            report(30, f"Downloading official standalone distribution from {fallback_url}...")
            return self._download_and_extract_archive(tool_id, tool_data, fallback_url, report, start_time)

        return InstallResult(
            success=False,
            tool_id=tool_id,
            installed_version=None,
            message=f"No verified installer or Winget package available for {tool_id} on Windows.",
            duration_seconds=time.time() - start_time,
            error="No installer source defined"
        )

    def _download_and_extract_archive(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        url: str,
        report_fn: Callable[[int, str], None],
        start_time: float
    ) -> InstallResult:
        """Downloads an official standalone archive and unpacks it to local app tools directory."""
        dry_run = self.config_mgr.is_dry_run()
        target_base = Path(os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))) / "eSimTools" / tool_id
        target_base.mkdir(parents=True, exist_ok=True)
        archive_path = target_base / "tool_download.zip"

        if dry_run:
            report_fn(100, f"[DRY RUN] Would download {url} and extract to {target_base}")
            return InstallResult(
                success=True,
                tool_id=tool_id,
                installed_version=None,
                message="[DRY RUN] Download and extraction previewed.",
                duration_seconds=0.0
            )

        try:
            report_fn(35, "Connecting to download server...")
            resp = requests.get(url, stream=True, timeout=30)
            resp.raise_for_status()

            total_size = int(resp.headers.get("content-length", 0))
            downloaded = 0

            with open(archive_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            pct = 35 + int((downloaded / total_size) * 45)
                            report_fn(pct, f"Downloading archive: {downloaded / 1024 / 1024:.1f} MB / {total_size / 1024 / 1024:.1f} MB")

            report_fn(85, "Extracting files...")
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(target_base)

            # Cleanup zip
            if archive_path.exists():
                archive_path.unlink()

            # Locate executable inside extracted subpath
            pkg_win = tool_data.get("packages", {}).get("windows", {})
            subpath = pkg_win.get("archive_subpath", "")
            exe_cand = target_base / subpath if subpath else None

            if not exe_cand or not exe_cand.is_file():
                # Search recursively for the executable
                exe_name = tool_data.get("executable_name", {}).get("windows", f"{tool_id}.exe")
                found = list(target_base.glob(f"**/{exe_name}"))
                if found:
                    exe_cand = found[0]

            if exe_cand and exe_cand.is_file():
                # Configure custom path
                self.config_mgr.set_custom_tool_path(tool_id, str(exe_cand))
                report_fn(100, f"Extraction complete and registered at: {exe_cand}")
                return InstallResult(
                    success=True,
                    tool_id=tool_id,
                    installed_version=None,
                    message=f"Successfully installed {tool_data.get('name', tool_id)} to {exe_cand}.",
                    duration_seconds=time.time() - start_time
                )
            else:
                return InstallResult(
                    success=False,
                    tool_id=tool_id,
                    installed_version=None,
                    message=f"Archive was extracted to {target_base}, but executable could not be identified.",
                    duration_seconds=time.time() - start_time,
                    error="Executable not found in archive"
                )

        except Exception as exc:
            logger.exception("Archive download/extract failed: %s", exc)
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"Download failed: {exc}",
                duration_seconds=time.time() - start_time,
                error=str(exc)
            )

    def update(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> InstallResult:
        """Updates tool using Winget upgrade or re-installing latest archive."""
        start_time = time.time()
        dry_run = self.config_mgr.is_dry_run()

        pkg_info = tool_data.get("packages", {}).get("windows", {})
        winget_id = pkg_info.get("winget_id")

        if self.has_winget and winget_id:
            if progress_callback:
                progress_callback(30, f"Upgrading {winget_id} via Winget...")
            cmd = [
                "winget", "upgrade",
                "--id", winget_id,
                "--silent",
                "--accept-package-agreements",
                "--accept-source-agreements"
            ]
            result = run_command(cmd, timeout=300, dry_run=dry_run)
            if result.returncode in [0, 3010]:
                return InstallResult(
                    success=True,
                    tool_id=tool_id,
                    installed_version=None,
                    message=f"Successfully updated {tool_data.get('name', tool_id)} via Winget.",
                    duration_seconds=time.time() - start_time
                )

        # Fallback to standard install routine for update
        return self.install(tool_id, tool_data, progress_callback)
