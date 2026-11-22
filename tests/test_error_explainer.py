"""Unit tests for Beginner-Friendly Error Explanation System."""

from core.error_explainer import ErrorExplainer, ExplainedError


def test_error_explainer_exec_not_found():
    exp = ErrorExplainer.explain("EXEC_NOT_FOUND", "FileNotFoundError: ngspice", {"tool_name": "Ngspice"})
    assert isinstance(exp, ExplainedError)
    assert exp.error_code == "EXEC_NOT_FOUND"
    assert "Ngspice Executable Not Found" in exp.title
    assert "could not be located" in exp.what_happened
    assert len(exp.how_to_fix) >= 2
    assert len(exp.suggested_actions) >= 2
    assert exp.can_auto_fix is True
    formatted = exp.to_formatted_text()
    assert "WHAT HAPPENED:" in formatted
    assert "WHY IT HAPPENED:" in formatted
    assert "HOW YOU CAN FIX IT:" in formatted


def test_error_explainer_permission_denied():
    exp = ErrorExplainer.explain("PERMISSION_DENIED", "Access is denied: C:\\Program Files\\KiCad")
    assert exp.error_code == "PERMISSION_DENIED"
    assert "Sufficient Privileges Not Available" in exp.title
    assert "Run as Administrator" in exp.how_to_fix[0]


def test_error_explainer_version_conflict():
    exp = ErrorExplainer.explain(
        "VERSION_CONFLICT",
        "",
        {"tool_name": "KiCad", "target_version": "6.0.11", "installed_version": "4.0.7"}
    )
    assert exp.error_code == "VERSION_CONFLICT"
    assert "Incompatible Version Detected" in exp.title
    assert "4.0.7" in exp.what_happened
    assert "6.0.11" in exp.what_happened


def test_error_explainer_deduction_from_text():
    # If error code is generic but text mentions network
    exp = ErrorExplainer.explain("ERROR", "Failed to connect: getaddrinfo failed")
    assert exp.error_code == "NETWORK_FAILED"
    assert "Network Connection Failed" in exp.title
