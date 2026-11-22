"""Unit tests for Configuration Manager, automated backups, and path validation."""

import tempfile
from pathlib import Path
from core.configuration_manager import ConfigurationManager


def test_config_manager_creation_and_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        assert cfg.get_selected_esim_release() == "eSim v2.4"
        assert cfg.is_dry_run() is False
        assert cfg.get_setting("theme") == "Dark"


def test_config_manager_backup_created_on_save():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        # Modify a setting
        cfg.set_setting("theme", "Light")
        assert cfg.get_setting("theme") == "Light"

        # Modify again to trigger backup
        cfg.set_setting("dry_run_mode", True)
        backups = cfg.list_backups()
        assert len(backups) >= 1
        assert "settings" in backups[0].name


def test_config_manager_reset_to_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        cfg.set_setting("theme", "Light")
        cfg.set_selected_esim_release("eSim v2.2")

        cfg.reset_to_defaults()
        assert cfg.get_setting("theme") == "Dark"
        assert cfg.get_selected_esim_release() == "eSim v2.4"


def test_runtime_dry_run_does_not_persist():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigurationManager(config_dir=tmpdir)
        assert cfg.is_dry_run() is False
        cfg.set_runtime_dry_run(True)
        assert cfg.is_dry_run() is True
        # Ensure setting on disk was not modified
        assert cfg.get_setting("dry_run_mode") is False
        # Reloading config fresh preserves False
        cfg2 = ConfigurationManager(config_dir=tmpdir)
        assert cfg2.is_dry_run() is False


def test_validate_executable_path():
    with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tf:
        tf.write(b"dummy")
        tf_path = tf.name

    try:
        assert ConfigurationManager.validate_executable_path(tf_path) is True
        assert ConfigurationManager.validate_executable_path("C:\\non_existent_fake_path.exe") is False
    finally:
        Path(tf_path).unlink(missing_ok=True)
