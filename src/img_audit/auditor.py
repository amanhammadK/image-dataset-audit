"""Dataset traversal, quality checks, split inference, and exact duplicate detection."""

from __future__ import annotations

import hashlib
import os
import re
import statistics
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from img_audit.models import (
    AuditReport,
    AuditSummary,
    AuditThresholds,
    DuplicateGroup,
    ImageRecord,
    Issue,
    IssueKind,
    Severity,
)
from img_audit.parsers import SUPPORTED_EXTENSIONS, parse_image_header

_SPLIT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"^(?:train|training|trn)(?:[_-]?\d+|[_-](?:images|imgs|set|split|data))?$"),
        "train",
    ),
    (
        re.compile(
            r"^(?:val|valid|validation|dev)(?:[_-]?\d+|[_-](?:images|imgs|set|split|data))?$"
        ),
        "val",
    ),
    (
        re.compile(
            r"^(?:test|testing|tst|eval|holdout)(?:[_-]?\d+|[_-](?:images|imgs|set|split|data))?$"
        ),
        "test",
    ),
]

_HASH_CHUNK_SIZE = 65536


def detect_split(path: str | Path, root: Path | None = None) -> str | None:
    """Infer dataset split (train, val, or test) from directory components."""
    file_path = Path(path)
    if root is not None and root.is_dir():
        try:
            rel_parent = file_path.relative_to(root).parent
            parts = [root.name, *rel_parent.parts]
        except ValueError:
            parts = list(file_path.parent.parts)
    else:
        parts = list(file_path.parent.parts)

    for part in parts:
        token = part.lower().strip()
        for pattern, canonical in _SPLIT_PATTERNS:
            if pattern.match(token):
                return canonical
    return None


def sha256_file(path: str | Path) -> str | None:
    """Compute SHA-256 hex digest of a file using streaming reads."""
    hasher = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(_HASH_CHUNK_SIZE)
                if not chunk:
                    break
                hasher.update(chunk)
    except OSError:
        return None
    return hasher.hexdigest()


def _iter_target_files(
    roots: list[Path],
    include_all_files: bool = False,
) -> list[tuple[Path, Path]]:
    """Collect (file_path, root_path) pairs deterministically across all scan roots."""
    targets: list[tuple[Path, Path]] = []
    seen: set[Path] = set()

    for root in roots:
        if root.is_file():
            resolved = root.resolve()
            if resolved not in seen:
                seen.add(resolved)
                targets.append((root, root.parent))
            continue

        if not root.is_dir():
            continue

        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            filenames.sort()
            base = Path(dirpath)
            for name in filenames:
                file_path = base / name
                if not include_all_files and file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                resolved = file_path.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    targets.append((file_path, root))

    return targets


def _evaluate_record_thresholds(record: ImageRecord, thresholds: AuditThresholds) -> None:
    """Attach resolution, aspect ratio, EXIF, and GPS leak findings to a record."""
    if record.width is not None and record.height is not None:
        if record.width < thresholds.min_width or record.height < thresholds.min_height:
            record.issues.append(
                Issue(
                    kind=IssueKind.TINY_RESOLUTION,
                    severity=Severity.WARNING,
                    message=(
                        f"Resolution {record.width}x{record.height} below minimum "
                        f"{thresholds.min_width}x{thresholds.min_height}"
                    ),
                    path=record.path,
                    details={
                        "width": record.width,
                        "height": record.height,
                        "min_width": thresholds.min_width,
                        "min_height": thresholds.min_height,
                    },
                )
            )

        if (thresholds.max_width is not None and record.width > thresholds.max_width) or (
            thresholds.max_height is not None and record.height > thresholds.max_height
        ):
            record.issues.append(
                Issue(
                    kind=IssueKind.OVERSIZED_RESOLUTION,
                    severity=Severity.WARNING,
                    message=f"Resolution {record.width}x{record.height} exceeds configured maximum",
                    path=record.path,
                    details={
                        "width": record.width,
                        "height": record.height,
                        "max_width": thresholds.max_width,
                        "max_height": thresholds.max_height,
                    },
                )
            )

        ratio = record.max_side_ratio
        if ratio is not None and ratio > thresholds.max_aspect_ratio:
            record.issues.append(
                Issue(
                    kind=IssueKind.EXTREME_ASPECT_RATIO,
                    severity=Severity.WARNING,
                    message=(
                        f"Extreme aspect ratio {ratio:.2f}:1 ({record.width}x{record.height}, "
                        f"limit {thresholds.max_aspect_ratio:.2f}:1)"
                    ),
                    path=record.path,
                    details={
                        "width": record.width,
                        "height": record.height,
                        "max_side_ratio": ratio,
                        "max_aspect_ratio": thresholds.max_aspect_ratio,
                    },
                )
            )

    if record.exif.has_gps:
        details: dict[str, object] = {"gps_tags": list(record.exif.gps_tags)}
        if record.exif.gps_latitude is not None and record.exif.gps_longitude is not None:
            details["latitude"] = record.exif.gps_latitude
            details["longitude"] = record.exif.gps_longitude
            coord_text = f" ({record.exif.gps_latitude:.6f}, {record.exif.gps_longitude:.6f})"
        else:
            coord_text = ""
        record.issues.append(
            Issue(
                kind=IssueKind.GPS_LEAK,
                severity=Severity.ERROR,
                message=f"EXIF GPS IFD privacy leak detected{coord_text}",
                path=record.path,
                details=details,
            )
        )
    elif record.exif.present and thresholds.flag_exif:
        exif_details: dict[str, object] = {"tag_count": record.exif.tag_count}
        if record.exif.make:
            exif_details["make"] = record.exif.make
        if record.exif.model:
            exif_details["model"] = record.exif.model
        record.issues.append(
            Issue(
                kind=IssueKind.EXIF_PRESENT,
                severity=Severity.INFO,
                message=f"EXIF metadata present ({record.exif.tag_count} tags)",
                path=record.path,
                details=exif_details,
            )
        )


def inspect_file(
    path: str | Path,
    thresholds: AuditThresholds | None = None,
    compute_hash: bool = True,
) -> ImageRecord:
    """Inspect a single image file, evaluate thresholds, and optionally compute SHA-256."""
    cfg = thresholds or AuditThresholds()
    file_path = Path(path)
    split = detect_split(file_path)
    record = parse_image_header(file_path, split=split)
    _evaluate_record_thresholds(record, cfg)
    if compute_hash and record.size_bytes > 0:
        record.sha256 = sha256_file(file_path)
    return record


def _find_duplicates(
    records: list[ImageRecord],
    hash_all: bool,
    workers: int,
) -> tuple[list[DuplicateGroup], list[Issue]]:
    """Find exact SHA-256 duplicate groups and cross-split leakage."""
    to_hash: list[ImageRecord] = []
    if hash_all:
        to_hash = [rec for rec in records if rec.size_bytes > 0]
    else:
        by_size: dict[int, list[ImageRecord]] = defaultdict(list)
        for rec in records:
            if rec.size_bytes > 0:
                by_size[rec.size_bytes].append(rec)
        for group in by_size.values():
            if len(group) >= 2:
                to_hash.extend(group)

    if to_hash:
        if workers > 1 and len(to_hash) >= 16:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                digests = list(pool.map(lambda r: sha256_file(r.path), to_hash))
            for rec, digest in zip(to_hash, digests, strict=True):
                rec.sha256 = digest
        else:
            for rec in to_hash:
                rec.sha256 = sha256_file(rec.path)

    by_hash: dict[str, list[ImageRecord]] = defaultdict(list)
    for rec in records:
        if rec.sha256:
            by_hash[rec.sha256].append(rec)

    dup_groups: list[DuplicateGroup] = []
    dup_issues: list[Issue] = []

    for digest, group in sorted(by_hash.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(group) < 2:
            continue
        sorted_group = sorted(group, key=lambda r: r.path)
        paths = [r.path for r in sorted_group]
        splits = sorted({r.split for r in sorted_group if r.split is not None})
        is_leakage = len(splits) >= 2
        dup_group = DuplicateGroup(
            sha256=digest,
            size_bytes=sorted_group[0].size_bytes,
            paths=paths,
            splits=splits,
            is_split_leakage=is_leakage,
        )
        dup_groups.append(dup_group)

        if is_leakage:
            dup_issues.append(
                Issue(
                    kind=IssueKind.SPLIT_LEAKAGE,
                    severity=Severity.ERROR,
                    message=(
                        f"Cross-split duplicate leakage across {', '.join(splits)} "
                        f"({len(paths)} files, sha256={digest[:12]})"
                    ),
                    path=paths[0],
                    details={
                        "sha256": digest,
                        "splits": splits,
                        "paths": paths,
                    },
                )
            )
        else:
            dup_issues.append(
                Issue(
                    kind=IssueKind.DUPLICATE,
                    severity=Severity.WARNING,
                    message=f"Exact duplicate group ({len(paths)} files, sha256={digest[:12]})",
                    path=paths[0],
                    details={
                        "sha256": digest,
                        "splits": splits,
                        "paths": paths,
                    },
                )
            )

    return dup_groups, dup_issues


def audit_paths(
    paths: list[str | Path],
    thresholds: AuditThresholds | None = None,
    workers: int = 1,
) -> AuditReport:
    """Audit one or more files or directories and return a structured AuditReport."""
    start = time.perf_counter()
    cfg = thresholds or AuditThresholds()
    root_paths = [Path(p) for p in paths]

    targets = _iter_target_files(root_paths, include_all_files=cfg.include_all_files)

    def _process(item: tuple[Path, Path]) -> ImageRecord:
        file_path, root_path = item
        split = detect_split(file_path, root=root_path)
        rec = parse_image_header(file_path, split=split)
        _evaluate_record_thresholds(rec, cfg)
        return rec

    if workers > 1 and len(targets) >= 32:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            records = list(pool.map(_process, targets))
    else:
        records = [_process(item) for item in targets]

    dup_groups: list[DuplicateGroup] = []
    dup_issues: list[Issue] = []
    if cfg.check_duplicates or cfg.hash_all:
        dup_groups, dup_issues = _find_duplicates(records, hash_all=cfg.hash_all, workers=workers)

    elapsed = max(time.perf_counter() - start, 1e-6)

    # Aggregate summary metrics
    summary = AuditSummary(
        total_files=len(records),
        total_bytes=sum(r.size_bytes for r in records),
        elapsed_seconds=elapsed,
        files_per_second=len(records) / elapsed if records else 0.0,
    )

    format_counter: Counter[str] = Counter()
    split_counter: Counter[str] = Counter()
    widths: list[int] = []
    heights: list[int] = []
    all_issues: list[Issue] = []

    for rec in records:
        if rec.detected_format:
            format_counter[rec.detected_format] += 1
        else:
            format_counter["unknown"] += 1

        if rec.split:
            split_counter[rec.split] += 1

        if rec.exif.present:
            summary.exif_files += 1

        if not rec.is_corrupt and rec.width is not None and rec.height is not None:
            summary.valid_images += 1
            widths.append(rec.width)
            heights.append(rec.height)

        kinds = {issue.kind for issue in rec.issues}
        if IssueKind.CORRUPT in kinds:
            summary.corrupt_files += 1
        if IssueKind.TRUNCATED in kinds:
            summary.truncated_files += 1
        if IssueKind.EXTENSION_MISMATCH in kinds:
            summary.extension_mismatches += 1
        if IssueKind.TINY_RESOLUTION in kinds:
            summary.tiny_resolution += 1
        if IssueKind.OVERSIZED_RESOLUTION in kinds:
            summary.oversized_resolution += 1
        if IssueKind.EXTREME_ASPECT_RATIO in kinds:
            summary.extreme_aspect_ratios += 1
        if IssueKind.GPS_LEAK in kinds:
            summary.gps_leaks += 1

        all_issues.extend(rec.issues)

    all_issues.extend(dup_issues)

    summary.duplicate_groups = len(dup_groups)
    summary.duplicate_files = sum(len(g.paths) for g in dup_groups)
    summary.split_leakage_groups = sum(1 for g in dup_groups if g.is_split_leakage)
    summary.format_counts = dict(sorted(format_counter.items()))
    summary.split_counts = dict(sorted(split_counter.items()))

    if widths and heights:
        summary.min_width = min(widths)
        summary.max_width = max(widths)
        summary.median_width = int(statistics.median(widths))
        summary.min_height = min(heights)
        summary.max_height = max(heights)
        summary.median_height = int(statistics.median(heights))

    return AuditReport(
        roots=[str(p) for p in root_paths],
        thresholds=cfg,
        summary=summary,
        issues=all_issues,
        duplicates=dup_groups,
        records=records,
    )
