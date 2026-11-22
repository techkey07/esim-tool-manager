"""Unit tests for semantic version comparison and version utilities."""

import pytest
from utils.version_utils import (
    parse_version,
    compare_versions,
    is_version_in_range,
    clean_version_string,
    extract_version_with_regex
)
from core.version_manager import VersionManager


def test_clean_version_string():
    assert clean_version_string("v6.0.11") == "6.0.11"
    assert clean_version_string("ngspice-42") == "42"
    assert clean_version_string("version: 38.0.1-rc1") == "38.0.1"
    assert clean_version_string("kicad 7.0.2") == "7.0.2"


def test_compare_versions_semantic_not_alphabetical():
    # In alphabetical comparison, "10" < "2" and "42" < "5"
    # Semantically, 42 > 5 and 10 > 2.
    assert compare_versions("42", "5") == 1
    assert compare_versions("5", "42") == -1
    assert compare_versions("6.0.11", "6.0.2") == 1
    assert compare_versions("6.0.11", "6.0.11") == 0
    assert compare_versions("10.0.0", "9.9.9") == 1


def test_is_version_in_range():
    assert is_version_in_range("42", ">=38,<=43") is True
    assert is_version_in_range("38", ">=38,<=43") is True
    assert is_version_in_range("43", ">=38,<=43") is True
    assert is_version_in_range("44", ">=38,<=43") is False
    assert is_version_in_range("37", ">=38,<=43") is False

    assert is_version_in_range("6.0.11", ">=6.0.0,<8.0.0") is True
    assert is_version_in_range("7.0.5", ">=6.0.0,<8.0.0") is True
    assert is_version_in_range("8.0.0", ">=6.0.0,<8.0.0") is False


def test_extract_version_with_regex():
    out_ngspice = "** ngspice-42 : Circuit level simulation compiler\n** (c) ... 2024"
    ver = extract_version_with_regex(out_ngspice, r'(?:ngspice-?|version:\s*)([0-9]+(?:\.[0-9]+)*)')
    assert ver == "42"

    out_kicad = "Application: KiCad\nVersion: 6.0.11, release build"
    ver_k = extract_version_with_regex(out_kicad, r'(?:kicad\s+)?([0-9]+\.[0-9]+(?:\.[0-9]+)?)')
    assert ver_k == "6.0.11"


def test_version_manager_evaluation():
    vm = VersionManager()
    res = vm.evaluate_tool_version("ngspice", "42", "eSim v2.4")
    assert res["compatibility_status"] == "Recommended"
    assert res["is_outdated"] is False

    res_old = vm.evaluate_tool_version("ngspice", "30", "eSim v2.4")
    assert res_old["compatibility_status"] == "Incompatible"
    assert res_old["is_outdated"] is True
