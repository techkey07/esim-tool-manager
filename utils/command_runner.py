"""Safe subprocess execution utility with timeouts, dry-run support, and permission checking."""

import os
import platform
import subprocess
import time
from dataclasses import dataclass
from typing import List, Optional, Dict
from core.logger import get_logger

logger = get_logger()


@dataclass
class CommandResult:
    """Encapsulates the result of a system command execution."""
    command: List[str]
    returncode: int
    stdout: str
    stderr: str
    duration: float
    timed_out: bool = False
    dry_run: bool = False
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.returncode == 0 and not self.timed_out and not self.error


def is_admin_or_root() -> bool:
    """Checks whether the current process has administrative or root privileges."""
    system = platform.system().lower()
    if system == "windows":
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    else:
        return os.geteuid() == 0 if hasattr(os, "geteuid") else False


def run_command(
    cmd: List[str],
    timeout: int = 30,
    cwd: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    dry_run: bool = False,
    shell: bool = False
) -> CommandResult:
    """Safely executes a system command without shell=True by default.
    Enforces timeout, logs operations, and supports dry-run mode.
    """
    if not cmd or not isinstance(cmd, list):
        raise ValueError("Command must be a non-empty list of strings.")

    cmd_str = " ".join(cmd)
    if dry_run:
        logger.info("[DRY RUN] Would execute command: %s (cwd=%s)", cmd_str, cwd)
        return CommandResult(
            command=cmd,
            returncode=0,
            stdout="[DRY RUN - Command not executed]",
            stderr="",
            duration=0.0,
            dry_run=True
        )

    logger.debug("Executing command: %s (timeout=%ds, cwd=%s)", cmd_str, timeout, cwd)
    start_time = time.time()

    # Merge environment if provided
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=proc_env,
            shell=shell
        )
        duration = time.time() - start_time
        logger.debug("Command finished: %s with return code %d in %.2fs", cmd_str, proc.returncode, duration)
        return CommandResult(
            command=cmd,
            returncode=proc.returncode,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            duration=duration,
            timed_out=False
        )
    except subprocess.TimeoutExpired as exc:
        duration = time.time() - start_time
        logger.warning("Command timed out after %ds: %s", timeout, cmd_str)
        return CommandResult(
            command=cmd,
            returncode=-1,
            stdout=exc.stdout if isinstance(exc.stdout, str) else "",
            stderr=exc.stderr if isinstance(exc.stderr, str) else "",
            duration=duration,
            timed_out=True,
            error=f"Command timed out after {timeout} seconds"
        )
    except FileNotFoundError as exc:
        duration = time.time() - start_time
        logger.debug("Command executable not found: %s (%s)", cmd[0], exc)
        return CommandResult(
            command=cmd,
            returncode=127,
            stdout="",
            stderr=str(exc),
            duration=duration,
            error=f"Executable '{cmd[0]}' not found on system"
        )
    except PermissionError as exc:
        duration = time.time() - start_time
        logger.warning("Permission denied executing: %s (%s)", cmd_str, exc)
        return CommandResult(
            command=cmd,
            returncode=126,
            stdout="",
            stderr=str(exc),
            duration=duration,
            error=f"Permission denied: {exc}"
        )
    except Exception as exc:
        duration = time.time() - start_time
        logger.exception("Unexpected error executing: %s", cmd_str)
        return CommandResult(
            command=cmd,
            returncode=-1,
            stdout="",
            stderr=str(exc),
            duration=duration,
            error=str(exc)
        )
