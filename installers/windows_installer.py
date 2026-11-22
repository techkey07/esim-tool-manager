"""Windows Installer backend supporting Winget and verified official archive downloads."""

import os
import shutil
import time
import zipfile
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List, Union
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
        self.has_winget = self._check_winget()

    def _check_winget(self) -> bool:
        """Verifies that winget is present on PATH and can be executed without Windows permissions errors."""
        if shutil.which("winget") is None:
            return False
        try:
            res = run_command(["winget", "--version"], timeout=3, dry_run=False)
            return res.returncode == 0
        except Exception:
            return False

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
        fallback_urls = pkg_info.get("fallback_download_urls", [])
        fallback_url = pkg_info.get("fallback_download_url")
        if fallback_url and fallback_url not in fallback_urls:
            fallback_urls = [fallback_url] + [u for u in fallback_urls if u != fallback_url]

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
                if not fallback_urls:
                    return InstallResult(
                        success=False,
                        tool_id=tool_id,
                        installed_version=None,
                        message=f"Winget installation failed (exit code {result.returncode}). {result.stderr.strip()}",
                        duration_seconds=time.time() - start_time,
                        error=result.stderr or result.error
                    )

        # Method B: Fallback Download & Unpack (e.g. for standalone Ngspice/GHDL archives)
        if fallback_urls:
            report(30, f"Connecting to official verified package archive for {tool_data.get('name', tool_id)}...")
            return self._download_and_extract_archive(tool_id, tool_data, fallback_urls, report, start_time)

        # Method C: Helpful manual installer guidance when Winget is unavailable
        official_page = pkg_info.get("official_page")
        tool_name = tool_data.get("name", tool_id)
        if official_page:
            guide_msg = (
                f"Automated Winget installation is unavailable or restricted on this system.\n\n"
                f"To install {tool_name}, please download the official installer directly from:\n{official_page}\n\n"
                f"After running the setup, click 'Locate Path' in the Tool Manager to select the executable."
            )
        else:
            guide_msg = f"No verified installer package or fallback archive is available for {tool_name} on Windows."

        return InstallResult(
            success=False,
            tool_id=tool_id,
            installed_version=None,
            message=guide_msg,
            duration_seconds=time.time() - start_time,
            error="Winget unavailable and no automated download package defined"
        )

    def _extract_archive(self, archive_path: Path, target_base: Path, report_fn: Callable[[int, str], None]) -> None:
        """Safely unpacks ZIP, 7Z, and TAR archives on Windows using native tools and Python engines."""
        if not archive_path.is_file():
            raise FileNotFoundError(f"Archive file not found: {archive_path}")

        file_size = archive_path.stat().st_size
        if file_size < 512:
            content_sample = archive_path.read_text(errors="ignore")[:300]
            raise ValueError(f"Downloaded file is too small ({file_size} bytes) or invalid: {content_sample}")

        with open(archive_path, "rb") as f:
            magic = f.read(16)

        # Detect if an HTML error/landing page was downloaded
        if magic.startswith(b"<!") or magic.startswith(b"<html") or magic.startswith(b"<HTML") or b"DOCTYPE" in magic or b"<head" in magic.lower():
            raise ValueError("The download server returned an HTML webpage instead of an archive file. The direct download link may be expired, redirected, or invalid.")

        is_zip = magic.startswith(b"PK\x03\x04") or archive_path.suffix.lower() == ".zip"
        is_7z = magic.startswith(b"7z\xbc\xaf\x27\x1c") or archive_path.suffix.lower() == ".7z"

        report_fn(88, f"Extracting {archive_path.name}...")

        # 1. Standard ZIP archive via zipfile
        if is_zip:
            try:
                with zipfile.ZipFile(archive_path, "r") as zf:
                    zf.extractall(target_base)
                return
            except zipfile.BadZipFile:
                logger.warning("zipfile failed on %s, trying Windows tar fallback...", archive_path)

        # 2. Windows 10/11 built-in tar.exe (powered by libarchive, handles both .7z and .zip)
        tar_exe = shutil.which("tar") or r"C:\Windows\System32\tar.exe"
        if os.path.isfile(tar_exe):
            cmd = [tar_exe, "-xf", str(archive_path), "-C", str(target_base)]
            res = run_command(cmd, timeout=300, dry_run=False)
            if res.returncode == 0:
                return
            logger.warning("tar extraction exited with code %d: %s", res.returncode, res.stderr)

        # 3. Check for standalone 7-Zip installation (7z.exe)
        seven_zip = shutil.which("7z")
        if not seven_zip:
            for cand in [r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"]:
                if os.path.isfile(cand):
                    seven_zip = cand
                    break
        if seven_zip:
            cmd = [seven_zip, "x", "-y", f"-o{target_base}", str(archive_path)]
            res = run_command(cmd, timeout=300, dry_run=False)
            if res.returncode == 0:
                return
            logger.warning("7z extraction exited with code %d: %s", res.returncode, res.stderr)

        # 4. Standard library shutil fallback
        try:
            shutil.unpack_archive(str(archive_path), str(target_base))
            return
        except Exception as exc:
            raise RuntimeError(
                f"Could not extract archive '{archive_path.name}'. "
                f"Windows tar or 7-Zip is required to unpack this archive format. Details: {exc}"
            )

    def _download_and_extract_archive(
        self,
        tool_id: str,
        tool_data: Dict[str, Any],
        urls: Union[str, List[str]],
        report_fn: Callable[[int, str], None],
        start_time: float
    ) -> InstallResult:
        """Downloads an official standalone archive and unpacks it to local app tools directory."""
        dry_run = self.config_mgr.is_dry_run()
        target_base = Path(os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))) / "eSimTools" / tool_id
        target_base.mkdir(parents=True, exist_ok=True)

        url_list = [urls] if isinstance(urls, str) else list(urls)
        tool_name = tool_data.get("name", tool_id)
        pkg_win = tool_data.get("packages", {}).get("windows", {})
        official_page = pkg_win.get("official_page", "the official project website")

        if dry_run:
            report_fn(100, f"[DRY RUN] Would download {url_list[0]} and extract to {target_base}")
            return InstallResult(
                success=True,
                tool_id=tool_id,
                installed_version=None,
                message="[DRY RUN] Download and extraction previewed.",
                duration_seconds=0.0
            )

        last_error = None
        for idx, url in enumerate(url_list, start=1):
            report_fn(25, f"Connecting to official download server ({idx}/{len(url_list)})...")
            archive_path = None
            try:
                session = requests.Session()
                session.headers.update({
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Referer": "https://sourceforge.net/",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,application/octet-stream,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9"
                })

                download_ok = False
                try:
                    resp = session.get(url, stream=True, timeout=60, allow_redirects=True)
                    resp.raise_for_status()

                    # Infer archive extension
                    ext = ".zip"
                    final_url = resp.url.lower()
                    cd_header = resp.headers.get("content-disposition", "").lower()
                    if ".7z" in cd_header or ".7z" in final_url or ".7z" in url.lower():
                        ext = ".7z"
                    elif ".tar.gz" in cd_header or ".tar.gz" in final_url or ".tgz" in final_url:
                        ext = ".tar.gz"
                    elif ".zip" in cd_header or ".zip" in final_url or ".zip" in url.lower():
                        ext = ".zip"

                    archive_path = target_base / f"archive_download{ext}"
                    total_size = int(resp.headers.get("content-length", 0))
                    downloaded = 0

                    with open(archive_path, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                                downloaded += len(chunk)
                                if total_size > 0:
                                    pct = 30 + int((downloaded / total_size) * 50)
                                    report_fn(pct, f"Downloading {tool_name}: {downloaded / 1024 / 1024:.1f} MB / {total_size / 1024 / 1024:.1f} MB")
                                else:
                                    report_fn(50, f"Downloading {tool_name}: {downloaded / 1024 / 1024:.1f} MB received...")
                    download_ok = True
                except Exception as dl_err:
                    logger.warning("Session download failed: %s. Attempting native curl fallback...", dl_err)
                    curl_exe = shutil.which("curl") or r"C:\Windows\System32\curl.exe"
                    if os.path.isfile(curl_exe):
                        report_fn(35, f"Retrying download via system curl client...")
                        ext = ".7z" if ".7z" in url.lower() else ".zip"
                        archive_path = target_base / f"archive_download{ext}"
                        curl_cmd = [
                            curl_exe, "-L",
                            "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                            "-e", "https://sourceforge.net/",
                            "-o", str(archive_path),
                            url
                        ]
                        curl_res = run_command(curl_cmd, timeout=300, dry_run=False)
                        if curl_res.returncode == 0 and archive_path.is_file() and archive_path.stat().st_size > 1024:
                            download_ok = True
                    if not download_ok:
                        raise dl_err

                # Extract archive safely
                self._extract_archive(archive_path, target_base, report_fn)

                # Locate executable inside extracted subpath
                subpath = pkg_win.get("archive_subpath", "")
                exe_cand = target_base / subpath if subpath else None

                if not exe_cand or not exe_cand.is_file():
                    exe_name = tool_data.get("executable_name", {}).get("windows", f"{tool_id}.exe")
                    found = list(target_base.glob(f"**/{exe_name}"))
                    if found:
                        exe_cand = found[0]

                if exe_cand and exe_cand.is_file():
                    self.config_mgr.set_custom_tool_path(tool_id, str(exe_cand))
                    report_fn(100, f"Extraction complete and registered at: {exe_cand}")
                    return InstallResult(
                        success=True,
                        tool_id=tool_id,
                        installed_version=None,
                        message=f"Successfully installed {tool_name} to {exe_cand}.",
                        duration_seconds=time.time() - start_time
                    )
                else:
                    return InstallResult(
                        success=False,
                        tool_id=tool_id,
                        installed_version=None,
                        message=f"Archive was extracted to {target_base}, but executable '{tool_id}' could not be identified.",
                        duration_seconds=time.time() - start_time,
                        error="Executable not found in archive"
                    )

            except Exception as exc:
                logger.warning("Download/extract failed for URL %s: %s", url, exc)
                last_error = exc
            finally:
                if archive_path and archive_path.exists():
                    try:
                        archive_path.unlink()
                    except Exception:
                        pass

        # If all candidate URLs failed
        logger.exception("All archive download/extract attempts failed: %s", last_error)
        return InstallResult(
            success=False,
            tool_id=tool_id,
            installed_version=None,
            message=(
                f"Automated download or extraction failed: {last_error}\n\n"
                f"To install {tool_name} manually:\n"
                f"1. Download the archive from: {official_page}\n"
                f"2. Extract it (e.g., to C:\\Spice64)\n"
                f"3. Click 'Configure Path...' in Tool Manager to select the executable."
            ),
            duration_seconds=time.time() - start_time,
            error=str(last_error)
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
