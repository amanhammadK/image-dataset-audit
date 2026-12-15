"""Output formatters for text, JSON, and Markdown dataset health cards."""

from __future__ import annotations

import json

from img_audit.models import AuditReport, ImageRecord, IssueKind, Severity


def _human_bytes(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


def _health_status(report: AuditReport) -> str:
    s = report.summary
    if s.corrupt_files or s.truncated_files or s.gps_leaks or s.split_leakage_groups:
        return "FAIL (critical issues found)"
    if (
        s.extension_mismatches
        or s.tiny_resolution
        or s.oversized_resolution
        or s.extreme_aspect_ratios
        or s.duplicate_groups
    ):
        return "WARN (quality issues found)"
    return "PASS (clean dataset)"


def format_json(report: AuditReport, include_records: bool = False) -> str:
    """Render an AuditReport as formatted JSON."""
    return json.dumps(report.to_dict(include_records=include_records), indent=2)


def format_text(report: AuditReport, max_issues: int = 50) -> str:
    """Render an AuditReport as a concise terminal report."""
    s = report.summary
    lines: list[str] = [
        "Image Dataset Audit Report",
        "==========================",
        f"Status      : {_health_status(report)}",
        f"Targets     : {', '.join(report.roots)}",
        f"Files       : {s.total_files} scanned "
        f"({s.valid_images} valid, {_human_bytes(s.total_bytes)})",
        f"Throughput  : {s.files_per_second:,.1f} files/sec ({s.elapsed_seconds:.3f}s)",
    ]

    if s.format_counts:
        fmt_str = ", ".join(f"{k.upper()}={v}" for k, v in s.format_counts.items())
        lines.append(f"Formats     : {fmt_str}")
    if s.split_counts:
        split_str = ", ".join(f"{k}={v}" for k, v in s.split_counts.items())
        lines.append(f"Splits      : {split_str}")
    if s.min_width is not None and s.min_height is not None:
        lines.append(
            f"Dimensions  : W[{s.min_width}..{s.max_width}, med {s.median_width}] "
            f"x H[{s.min_height}..{s.max_height}, med {s.median_height}]"
        )

    lines.extend(
        [
            "",
            "Checks Summary",
            "--------------",
            f"  Corrupt files          : {s.corrupt_files}",
            f"  Truncated files        : {s.truncated_files}",
            f"  Extension mismatches   : {s.extension_mismatches}",
            f"  Tiny resolution        : {s.tiny_resolution}",
            f"  Oversized resolution   : {s.oversized_resolution}",
            f"  Extreme aspect ratios  : {s.extreme_aspect_ratios}",
            f"  EXIF metadata files    : {s.exif_files}",
            f"  EXIF GPS leaks         : {s.gps_leaks}",
            f"  Duplicate groups       : {s.duplicate_groups} ({s.duplicate_files} files)",
            f"  Cross-split leakage    : {s.split_leakage_groups} groups",
        ]
    )

    if report.issues:
        lines.extend(["", f"Findings ({len(report.issues)} total)"])
        lines.append("--------------")
        for issue in report.issues[:max_issues]:
            loc = f" {issue.path}" if issue.path else ""
            lines.append(
                f"  [{issue.severity.value.upper():7s}] [{issue.kind.value}]{loc}: {issue.message}"
            )
        remaining = len(report.issues) - max_issues
        if remaining > 0:
            lines.append(f"  ... and {remaining} more findings (use --format json for full list)")

    return "\n".join(lines)


def _sev_badge(count: int, label: str) -> str:
    return label if count else "OK"


def format_markdown(report: AuditReport, max_issues: int = 50) -> str:
    """Render an AuditReport as a Markdown dataset health card."""
    s = report.summary
    dup_cell = f"{s.duplicate_groups} ({s.duplicate_files} files)"
    lines: list[str] = [
        "# Image Dataset Health Card",
        "",
        f"- **Status:** {_health_status(report)}",
        f"- **Targets:** `{', '.join(report.roots)}`",
        f"- **Files Scanned:** {s.total_files} "
        f"({s.valid_images} valid, {_human_bytes(s.total_bytes)})",
        f"- **Scan Throughput:** {s.files_per_second:,.1f} files/sec ({s.elapsed_seconds:.3f}s)",
        "",
        "## Audit Summary",
        "",
        "| Check | Count | Severity |",
        "| --- | ---: | --- |",
        f"| Corrupt files | {s.corrupt_files} | {_sev_badge(s.corrupt_files, 'ERROR')} |",
        f"| Truncated files | {s.truncated_files} | {_sev_badge(s.truncated_files, 'ERROR')} |",
        f"| Cross-split duplicate leakage | {s.split_leakage_groups} | "
        f"{_sev_badge(s.split_leakage_groups, 'ERROR')} |",
        f"| EXIF GPS privacy leaks | {s.gps_leaks} | {_sev_badge(s.gps_leaks, 'ERROR')} |",
        f"| Extension / magic-byte mismatches | {s.extension_mismatches} | "
        f"{_sev_badge(s.extension_mismatches, 'WARN')} |",
        f"| Tiny resolution outliers | {s.tiny_resolution} | "
        f"{_sev_badge(s.tiny_resolution, 'WARN')} |",
        f"| Oversized resolution outliers | {s.oversized_resolution} | "
        f"{_sev_badge(s.oversized_resolution, 'WARN')} |",
        f"| Extreme aspect ratios | {s.extreme_aspect_ratios} | "
        f"{_sev_badge(s.extreme_aspect_ratios, 'WARN')} |",
        f"| Duplicate groups (all) | {dup_cell} | {_sev_badge(s.duplicate_groups, 'WARN')} |",
        f"| Files with EXIF metadata | {s.exif_files} | INFO |",
    ]

    if s.format_counts:
        lines.extend(["", "## Format Distribution", "", "| Format | Files |", "| --- | ---: |"])
        for fmt, count in s.format_counts.items():
            lines.append(f"| {fmt.upper()} | {count} |")

    if s.split_counts:
        lines.extend(["", "## Split Distribution", "", "| Split | Files |", "| --- | ---: |"])
        for split_name, count in s.split_counts.items():
            lines.append(f"| {split_name} | {count} |")

    if s.min_width is not None and s.min_height is not None:
        lines.extend(
            [
                "",
                "## Dimension Distribution",
                "",
                "| Axis | Min | Median | Max |",
                "| --- | ---: | ---: | ---: |",
                f"| Width (px) | {s.min_width} | {s.median_width} | {s.max_width} |",
                f"| Height (px) | {s.min_height} | {s.median_height} | {s.max_height} |",
            ]
        )

    if report.duplicates:
        lines.extend(
            [
                "",
                "## Duplicate Groups",
                "",
                "| SHA-256 (prefix) | Files | Splits | Leakage | Sample Paths |",
                "| --- | ---: | --- | --- | --- |",
            ]
        )
        for group in report.duplicates[:max_issues]:
            splits_str = ", ".join(group.splits) if group.splits else "-"
            sample = ", ".join(f"`{p}`" for p in group.paths[:3])
            if len(group.paths) > 3:
                sample += f" (+{len(group.paths) - 3} more)"
            lines.append(
                f"| `{group.sha256[:12]}` | {len(group.paths)} | {splits_str} | "
                f"{'YES' if group.is_split_leakage else 'no'} | {sample} |"
            )

    non_dup_issues = [
        i for i in report.issues if i.kind not in (IssueKind.DUPLICATE, IssueKind.SPLIT_LEAKAGE)
    ]
    if non_dup_issues:
        lines.extend(
            [
                "",
                "## File Findings",
                "",
                "| Severity | Check | File | Details |",
                "| --- | --- | --- | --- |",
            ]
        )
        for issue in non_dup_issues[:max_issues]:
            path_cell = f"`{issue.path}`" if issue.path else "-"
            lines.append(
                f"| {issue.severity.value.upper()} | `{issue.kind.value}` "
                f"| {path_cell} | {issue.message} |"
            )
        remaining = len(non_dup_issues) - max_issues
        if remaining > 0:
            lines.append(f"\n_Truncated {remaining} additional findings._")

    return "\n".join(lines)


def format_record_text(record: ImageRecord) -> str:
    """Render a single inspected ImageRecord for terminal output."""
    dims = f"{record.width}x{record.height}" if record.width and record.height else "unknown"
    ratio = f"{record.aspect_ratio:.4f}" if record.aspect_ratio is not None else "n/a"
    lines = [
        f"File        : {record.path}",
        f"Size        : {_human_bytes(record.size_bytes)} ({record.size_bytes} bytes)",
        f"Format      : {(record.detected_format or 'unknown').upper()}"
        + (f" ({record.subtype})" if record.subtype else ""),
        f"Dimensions  : {dims} (aspect ratio {ratio})",
        f"Color       : mode={record.color_mode or 'unknown'}, "
        f"channels={record.channels or 'unknown'}, bit_depth={record.bit_depth or 'unknown'}",
        f"Split       : {record.split or 'unassigned'}",
    ]
    if record.sha256:
        lines.append(f"SHA-256     : {record.sha256}")
    if record.exif.present:
        exif_summary = f"present ({record.exif.tag_count} tags, {record.exif.byte_order}-endian)"
        if record.exif.make or record.exif.model:
            cam = " ".join(part for part in (record.exif.make, record.exif.model) if part)
            exif_summary += f", device={cam}"
        lines.append(f"EXIF        : {exif_summary}")
        if record.exif.has_gps:
            if record.exif.gps_latitude is not None and record.exif.gps_longitude is not None:
                lat = record.exif.gps_latitude
                lon = record.exif.gps_longitude
                lines.append(f"GPS Leak    : YES ({lat:.6f}, {lon:.6f})")
            else:
                lines.append(f"GPS Leak    : YES (tags: {', '.join(record.exif.gps_tags)})")
        else:
            lines.append("GPS Leak    : no")
    else:
        lines.append("EXIF        : none")

    if record.issues:
        lines.append("Issues      :")
        for issue in record.issues:
            marker = "!" if issue.severity == Severity.ERROR else "-"
            lines.append(f"  {marker} [{issue.kind.value}] {issue.message}")
    else:
        lines.append("Issues      : none")

    return "\n".join(lines)
