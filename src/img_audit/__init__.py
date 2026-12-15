"""Zero-dependency binary image dataset auditor."""

from __future__ import annotations

from img_audit.auditor import audit_paths, detect_split, inspect_file
from img_audit.models import (
    AuditReport,
    AuditSummary,
    AuditThresholds,
    DuplicateGroup,
    ExifInfo,
    ImageRecord,
    Issue,
    IssueKind,
    Severity,
)
from img_audit.reporters import format_json, format_markdown, format_text

__version__ = "0.1.0"

__all__ = [
    "AuditReport",
    "AuditSummary",
    "AuditThresholds",
    "DuplicateGroup",
    "ExifInfo",
    "ImageRecord",
    "Issue",
    "IssueKind",
    "Severity",
    "__version__",
    "audit_paths",
    "detect_split",
    "format_json",
    "format_markdown",
    "format_text",
    "inspect_file",
]
