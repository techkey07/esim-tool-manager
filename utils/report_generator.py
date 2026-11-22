"""Report generation utility for System Scan results (TXT & JSON)."""

import json
from datetime import datetime
from typing import Dict, Any


def generate_text_report(scan_data: Dict[str, Any]) -> str:
    """Generates a clean, beginner-friendly formatted text report from scan data."""
    timestamp = scan_data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    os_info = scan_data.get("os_info", {})
    tools = scan_data.get("tools", {})
    python_deps = scan_data.get("python_dependencies", {})
    readiness = scan_data.get("readiness_score", 0)
    issues = scan_data.get("issues", [])
    repairs = scan_data.get("recommended_repairs", [])
    target_release = scan_data.get("target_esim_release", "eSim v2.4")

    lines = [
        "=" * 64,
        "          eSim AUTOMATED TOOL MANAGER - SYSTEM SCAN REPORT",
        "=" * 64,
        f"Generated At:         {timestamp}",
        f"Target eSim Release:  {target_release}",
        f"Operating System:     {os_info.get('os_type', 'Unknown')} ({os_info.get('distro_name', '')} {os_info.get('os_version', '')})".strip(),
        f"Architecture:         {os_info.get('architecture', 'Unknown')}",
        f"Package Manager:      {os_info.get('package_manager', 'None')}",
        f"System Readiness:     {readiness:.1f}%",
        "-" * 64,
        "TOOL STATUS OVERVIEW:",
        "-" * 64,
    ]

    for tool_id, info in tools.items():
        name = info.get("name", tool_id)
        status = info.get("status", "Unknown")
        ver = info.get("installed_version") or "Not Detected"
        rec_ver = info.get("recommended_version", "N/A")
        compat = info.get("compatibility_status", "Unknown")
        path = info.get("path") or "Not configured"

        lines.append(f"• {name} ({tool_id}):")
        lines.append(f"    Status:               {status}")
        lines.append(f"    Installed Version:    {ver}")
        lines.append(f"    Recommended Version:  {rec_ver}")
        lines.append(f"    Compatibility:        {compat}")
        lines.append(f"    Executable Path:      {path}")
        if info.get("notes"):
            lines.append(f"    Note:                 {info.get('notes')}")
        lines.append("")

    lines.extend([
        "-" * 64,
        "PYTHON DEPENDENCIES:",
        "-" * 64,
    ])

    for pkg_id, p_info in python_deps.items():
        p_name = p_info.get("name", pkg_id)
        p_status = p_info.get("status", "Unknown")
        p_ver = p_info.get("installed_version") or "Missing"
        p_req = p_info.get("required_version", "Any")
        lines.append(f"  [{p_status.upper():<9}] {p_name:<16} (Installed: {p_ver}, Required: >={p_req})")

    lines.extend([
        "-" * 64,
        f"OVERALL SYSTEM STATUS & ISSUES FOUND ({len(issues)} issue{'s' if len(issues) != 1 else ''}):",
        "-" * 64,
    ])

    if not issues:
        lines.append("  ✓ All required tools and dependencies are properly installed and verified!")
        lines.append("  ✓ System is ready for eSim circuit simulation and schematic design.")
    else:
        for idx, issue in enumerate(issues, start=1):
            lines.append(f"  {idx}. [{issue.get('severity', 'WARNING').upper()}] {issue.get('title', 'Unknown Issue')}")
            lines.append(f"     Problem: {issue.get('description', '')}")
            if issue.get("suggestion"):
                lines.append(f"     Suggestion: {issue.get('suggestion')}")
            lines.append("")

    if repairs:
        lines.extend([
            "-" * 64,
            f"RECOMMENDED REPAIRS ({len(repairs)} available):",
            "-" * 64,
        ])
        for idx, r in enumerate(repairs, start=1):
            lines.append(f"  [{idx}] {r.get('title')}: {r.get('description')}")
            lines.append(f"      Safe Action: {r.get('action_type')}")
        lines.append("")
        lines.append("Use the 'Repair Center' in eSim Tool Manager to apply these fixes safely.")

    lines.append("=" * 64)
    return "\n".join(lines)


def generate_json_report(scan_data: Dict[str, Any]) -> str:
    """Serializes scan data into pretty-printed JSON."""
    return json.dumps(scan_data, indent=2)
