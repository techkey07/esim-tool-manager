"""Version parsing, comparison, and validation utilities using packaging."""

import re
from typing import Optional, Tuple
from packaging import version
from packaging.specifiers import SpecifierSet, InvalidSpecifier


def clean_version_string(ver_str: str) -> str:
    """Cleans up version strings by removing common prefixes, git hashes, or dirty tags."""
    if not ver_str:
        return ""
    
    # Strip whitespace and common prefixes
    cleaned = ver_str.strip()
    cleaned = re.sub(r'^(?:v|ver|version|ngspice-|kicad-|ghdl-)\s*', '', cleaned, flags=re.IGNORECASE)
    
    # Extract leading semantic version digits e.g. "6.0.11-1" -> "6.0.11", "42" -> "42"
    match = re.search(r'([0-9]+(?:\.[0-9]+)*(?:\.[0-9]+)?)', cleaned)
    if match:
        return match.group(1)
    return cleaned


def parse_version(ver_str: str) -> Optional[version.Version]:
    """Safely parses a version string using packaging.version.
    Returns None if parsing fails.
    """
    cleaned = clean_version_string(ver_str)
    if not cleaned:
        return None
    try:
        return version.parse(cleaned)
    except version.InvalidVersion:
        # Fallback: extract only the first numeric sequence
        m = re.search(r'^[0-9]+', cleaned)
        if m:
            try:
                return version.parse(m.group(0))
            except Exception:
                pass
        return None


def compare_versions(ver_a: str, ver_b: str) -> int:
    """Compares two version strings semantically.
    Returns:
       1 if ver_a > ver_b
       0 if ver_a == ver_b
      -1 if ver_a < ver_b
    Raises ValueError if either version cannot be parsed.
    """
    va = parse_version(ver_a)
    vb = parse_version(ver_b)
    if va is None or vb is None:
        raise ValueError(f"Cannot semantically compare versions: '{ver_a}' and '{ver_b}'")
    
    if va > vb:
        return 1
    elif va < vb:
        return -1
    return 0


def is_version_in_range(ver_str: str, spec_str: str) -> bool:
    """Checks whether a version string matches a PEP 440 specifier (e.g. '>=38,<=43').
    Returns False if version is invalid or does not match.
    """
    parsed = parse_version(ver_str)
    if parsed is None or not spec_str:
        return False
    try:
        spec = SpecifierSet(spec_str)
        return parsed in spec
    except (InvalidSpecifier, Exception):
        # Fallback manual range parsing for min and max
        return _fallback_range_check(parsed, spec_str)


def _fallback_range_check(ver_obj: version.Version, spec_str: str) -> bool:
    """Fallback range check if specifier string syntax varies."""
    parts = [p.strip() for p in spec_str.split(",") if p.strip()]
    for part in parts:
        if part.startswith(">="):
            limit = parse_version(part[2:])
            if limit and ver_obj < limit:
                return False
        elif part.startswith("<="):
            limit = parse_version(part[2:])
            if limit and ver_obj > limit:
                return False
        elif part.startswith(">"):
            limit = parse_version(part[1:])
            if limit and ver_obj <= limit:
                return False
        elif part.startswith("<"):
            limit = parse_version(part[1:])
            if limit and ver_obj >= limit:
                return False
        elif part.startswith("=="):
            limit = parse_version(part[2:])
            if limit and ver_obj != limit:
                return False
    return True


def extract_version_with_regex(output: str, regex_pattern: str) -> Optional[str]:
    """Applies a regular expression to command output to extract the version string."""
    if not output or not regex_pattern:
        return None
    match = re.search(regex_pattern, output, flags=re.IGNORECASE | re.MULTILINE)
    if match:
        # If capture group exists, use it
        if match.groups():
            return match.group(1).strip()
        return match.group(0).strip()
    return None
