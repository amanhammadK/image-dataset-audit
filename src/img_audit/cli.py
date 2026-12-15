"""Command-line interface for img-audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from img_audit import __version__
from img_audit.auditor import audit_paths, inspect_file
from img_audit.models import AuditReport, AuditThresholds, IssueKind, Severity
from img_audit.reporters import format_json, format_markdown, format_record_text, format_text

_FAIL_ON_CHOICES = (
    "none",
    "error",
    "warning",
    "any",
    "corrupt",
    "leakage",
    "gps",
    "duplicates",
)


def _should_fail(report: AuditReport, fail_on: str) -> bool:
    if fail_on == "none":
        return False
    if fail_on == "any":
        return len(report.issues) > 0
    if fail_on == "error":
        return any(i.severity == Severity.ERROR for i in report.issues)
    if fail_on == "warning":
        return any(i.severity in (Severity.ERROR, Severity.WARNING) for i in report.issues)
    if fail_on == "corrupt":
        return (report.summary.corrupt_files + report.summary.truncated_files) > 0
    if fail_on == "leakage":
        return report.summary.split_leakage_groups > 0
    if fail_on == "gps":
        return report.summary.gps_leaks > 0
    if fail_on == "duplicates":
        return report.summary.duplicate_groups > 0
    return False


def _validate_paths(paths: list[str]) -> int | None:
    missing = [p for p in paths if not Path(p).exists()]
    if missing:
        for p in missing:
            print(f"img-audit: path not found: {p}", file=sys.stderr)
        return 2
    return None


def _write_output(content: str, output_path: str | None) -> None:
    if output_path:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content + "\n", encoding="utf-8")
    else:
        print(content)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="img-audit",
        description=(
            "Zero-dependency binary image dataset auditor for PNG, JPEG, WebP, GIF, and BMP."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"img-audit {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # scan subcommand
    scan_p = subparsers.add_parser(
        "scan",
        help="Audit one or more image files or dataset directories.",
    )
    scan_p.add_argument("paths", nargs="+", help="Image files or dataset directories to scan.")
    scan_p.add_argument(
        "--format",
        choices=("text", "json", "markdown", "md"),
        default="text",
        help="Output report format (default: text).",
    )
    scan_p.add_argument(
        "-o",
        "--output",
        help="Write report to a file path instead of stdout.",
    )
    scan_p.add_argument(
        "--min-width",
        type=int,
        default=32,
        help="Minimum allowed image width in pixels (default: 32).",
    )
    scan_p.add_argument(
        "--min-height",
        type=int,
        default=32,
        help="Minimum allowed image height in pixels (default: 32).",
    )
    scan_p.add_argument(
        "--max-width",
        type=int,
        default=None,
        help="Optional maximum allowed image width in pixels.",
    )
    scan_p.add_argument(
        "--max-height",
        type=int,
        default=None,
        help="Optional maximum allowed image height in pixels.",
    )
    scan_p.add_argument(
        "--max-aspect-ratio",
        type=float,
        default=4.0,
        help="Maximum allowed aspect ratio max(w/h, h/w) (default: 4.0).",
    )
    scan_p.add_argument(
        "--no-duplicates",
        action="store_true",
        help="Skip SHA-256 duplicate and split-leakage detection for header-only speed.",
    )
    scan_p.add_argument(
        "--hash-all",
        action="store_true",
        help="Compute SHA-256 for every file instead of only same-size candidates.",
    )
    scan_p.add_argument(
        "--flag-exif",
        action="store_true",
        help=(
            "Emit INFO findings for every file containing EXIF metadata "
            "(GPS leaks are always flagged)."
        ),
    )
    scan_p.add_argument(
        "--all-files",
        action="store_true",
        help="Inspect all files in target directories regardless of file extension.",
    )
    scan_p.add_argument(
        "--include-records",
        action="store_true",
        help="Include per-file inspection records in JSON output.",
    )
    scan_p.add_argument(
        "--max-issues",
        type=int,
        default=50,
        help="Maximum findings displayed in text/markdown output (default: 50).",
    )
    scan_p.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Worker threads for parallel I/O on large datasets (default: 1).",
    )
    scan_p.add_argument(
        "--fail-on",
        choices=_FAIL_ON_CHOICES,
        default="none",
        help="Exit with code 1 when matching findings are detected (default: none).",
    )
    scan_p.add_argument(
        "--strict",
        action="store_true",
        help="Shorthand for --fail-on error.",
    )

    # inspect subcommand
    inspect_p = subparsers.add_parser(
        "inspect",
        help="Inspect binary headers, dimensions, EXIF/GPS, and SHA-256 of a single file.",
    )
    inspect_p.add_argument("path", help="Image file to inspect.")
    inspect_p.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    inspect_p.add_argument(
        "--no-hash",
        action="store_true",
        help="Skip SHA-256 computation.",
    )

    # duplicates subcommand
    dup_p = subparsers.add_parser(
        "duplicates",
        help="Find exact SHA-256 duplicates and cross-split train/val/test leakage.",
    )
    dup_p.add_argument("paths", nargs="+", help="Dataset directories to check for duplicates.")
    dup_p.add_argument(
        "--format",
        choices=("text", "json", "markdown", "md"),
        default="text",
        help="Output format (default: text).",
    )
    dup_p.add_argument(
        "-o",
        "--output",
        help="Write duplicate report to a file path instead of stdout.",
    )
    dup_p.add_argument(
        "--leakage-only",
        action="store_true",
        help="Only show duplicate groups that cross train/val/test splits.",
    )
    dup_p.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Worker threads for parallel I/O (default: 1).",
    )
    dup_p.add_argument(
        "--fail-on",
        choices=("none", "leakage", "duplicates"),
        default="none",
        help="Exit with code 1 if leakage or duplicates are detected (default: none).",
    )

    return parser


def _cmd_scan(args: argparse.Namespace) -> int:
    err = _validate_paths(args.paths)
    if err is not None:
        return err

    if args.min_width < 1 or args.min_height < 1 or args.max_aspect_ratio < 1.0:
        print("img-audit: thresholds must be positive (max-aspect-ratio >= 1.0)", file=sys.stderr)
        return 2

    thresholds = AuditThresholds(
        min_width=args.min_width,
        min_height=args.min_height,
        max_width=args.max_width,
        max_height=args.max_height,
        max_aspect_ratio=args.max_aspect_ratio,
        check_duplicates=not args.no_duplicates,
        hash_all=args.hash_all,
        flag_exif=args.flag_exif,
        include_all_files=args.all_files,
    )
    report = audit_paths(args.paths, thresholds=thresholds, workers=max(1, args.workers))

    if args.format == "json":
        rendered = format_json(report, include_records=args.include_records)
    elif args.format in ("markdown", "md"):
        rendered = format_markdown(report, max_issues=args.max_issues)
    else:
        rendered = format_text(report, max_issues=args.max_issues)

    _write_output(rendered, args.output)

    fail_on = "error" if args.strict and args.fail_on == "none" else args.fail_on
    return 1 if _should_fail(report, fail_on) else 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.is_file():
        print(f"img-audit: file not found: {args.path}", file=sys.stderr)
        return 2

    record = inspect_file(target, compute_hash=not args.no_hash)
    if args.format == "json":
        print(json.dumps(record.to_dict(), indent=2))
    else:
        print(format_record_text(record))

    has_error = any(i.severity == Severity.ERROR for i in record.issues)
    return 1 if has_error else 0


def _cmd_duplicates(args: argparse.Namespace) -> int:
    err = _validate_paths(args.paths)
    if err is not None:
        return err

    thresholds = AuditThresholds(check_duplicates=True)
    report = audit_paths(args.paths, thresholds=thresholds, workers=max(1, args.workers))
    groups = (
        [g for g in report.duplicates if g.is_split_leakage]
        if args.leakage_only
        else list(report.duplicates)
    )

    if args.format == "json":
        payload = {
            "roots": report.roots,
            "total_files": report.summary.total_files,
            "duplicate_groups": len(groups),
            "split_leakage_groups": sum(1 for g in groups if g.is_split_leakage),
            "groups": [g.to_dict() for g in groups],
        }
        rendered = json.dumps(payload, indent=2)
    elif args.format in ("markdown", "md"):
        lines = [
            "# Duplicate & Split Leakage Report",
            "",
            f"- **Files Scanned:** {report.summary.total_files}",
            f"- **Duplicate Groups:** {len(groups)}",
            f"- **Cross-Split Leakage Groups:** {sum(1 for g in groups if g.is_split_leakage)}",
            "",
        ]
        if groups:
            lines.extend(
                [
                    "| SHA-256 (prefix) | Count | Splits | Leakage | Paths |",
                    "| --- | ---: | --- | --- | --- |",
                ]
            )
            for g in groups:
                splits = ", ".join(g.splits) if g.splits else "-"
                paths_str = "<br>".join(f"`{p}`" for p in g.paths)
                lines.append(
                    f"| `{g.sha256[:12]}` | {len(g.paths)} | {splits} | "
                    f"{'YES' if g.is_split_leakage else 'no'} | {paths_str} |"
                )
        else:
            lines.append("No duplicate files detected.")
        rendered = "\n".join(lines)
    else:
        lines = [
            f"Scanned {report.summary.total_files} files in {report.summary.elapsed_seconds:.3f}s",
            f"Duplicate groups: {len(groups)} "
            f"(cross-split leakage: {sum(1 for g in groups if g.is_split_leakage)})",
        ]
        for g in groups:
            tag = "LEAKAGE" if g.is_split_leakage else "DUPLICATE"
            split_info = f" splits={','.join(g.splits)}" if g.splits else ""
            lines.append(f"\n[{tag}] sha256={g.sha256[:16]} size={g.size_bytes}B{split_info}")
            for p in g.paths:
                lines.append(f"  - {p}")
        rendered = "\n".join(lines)

    _write_output(rendered, args.output)

    if args.fail_on == "leakage":
        return 1 if any(g.is_split_leakage for g in report.duplicates) else 0
    if args.fail_on == "duplicates":
        return 1 if len(report.duplicates) > 0 else 0
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point for the img-audit CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "scan":
        return _cmd_scan(args)
    if args.command == "inspect":
        return _cmd_inspect(args)
    if args.command == "duplicates":
        return _cmd_duplicates(args)
    parser.error(f"Unknown command: {args.command}")
    return 2


__all__ = ["IssueKind", "main"]
