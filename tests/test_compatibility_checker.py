"""Unit tests for Compatibility Checker and eSim release matrix validation."""

import pytest
from core.compatibility_checker import (
    CompatibilityChecker,
    CompatibilityStatus,
    CompatibilityResult
)


def test_compatibility_checker_ngspice_recommended():
    checker = CompatibilityChecker()
    # eSim 2.4 recommended ngspice is 42
    res = checker.check_tool_compatibility("ngspice", "42", "eSim v2.4")
    assert res.status == CompatibilityStatus.RECOMMENDED
    assert res.can_proceed is True
    assert "matches the verified recommended version" in res.message


def test_compatibility_checker_ngspice_warning():
    checker = CompatibilityChecker()
    # eSim 2.4 range is >=38,<=43. Version 40 is compatible but differs from 42
    res = checker.check_tool_compatibility("ngspice", "40", "eSim v2.4")
    assert res.status == CompatibilityStatus.WARNING
    assert res.can_proceed is True
    assert "differs from recommended version 42" in res.message


def test_compatibility_checker_ngspice_incompatible():
    checker = CompatibilityChecker()
    # Version 26 is below minimum 38 for eSim 2.4
    res = checker.check_tool_compatibility("ngspice", "26", "eSim v2.4")
    assert res.status == CompatibilityStatus.INCOMPATIBLE
    assert res.can_proceed is False
    assert "incompatible" in res.message.lower()


def test_compatibility_checker_kicad_matrix():
    checker = CompatibilityChecker()
    # KiCad 6.0.11 recommended for eSim 2.4
    res_rec = checker.check_tool_compatibility("kicad", "6.0.11", "eSim v2.4")
    assert res_rec.status == CompatibilityStatus.RECOMMENDED

    # KiCad 7.0.2 is in warning range for eSim 2.4
    res_warn = checker.check_tool_compatibility("kicad", "7.0.2", "eSim v2.4")
    assert res_warn.status == CompatibilityStatus.WARNING

    # KiCad 4.0.7 is incompatible for eSim 2.4
    res_incompat = checker.check_tool_compatibility("kicad", "4.0.7", "eSim v2.4")
    assert res_incompat.status == CompatibilityStatus.INCOMPATIBLE


def test_compatibility_checker_unknown_tool():
    checker = CompatibilityChecker()
    res = checker.check_tool_compatibility("non_existent_tool_123", "1.0", "eSim v2.4")
    assert res.status == CompatibilityStatus.UNKNOWN
