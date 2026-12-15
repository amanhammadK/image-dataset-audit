"""Tests for dataset auditing, split leakage detection, and threshold checks."""

from __future__ import annotations

from pathlib import Path

from helpers import make_exif_tiff, make_jpeg, make_png
from img_audit.auditor import audit_paths, detect_split
from img_audit.models import AuditThresholds, IssueKind


def test_detect_split_matches_standard_folders_without_false_positives(tmp_path: Path) -> None:
    root = tmp_path / "test_workspace" / "dataset"
    assert detect_split(root / "train" / "cat.png", root=root) == "train"
    assert detect_split(root / "validation" / "cat.png", root=root) == "val"
    assert detect_split(root / "val2017" / "cat.png", root=root) == "val"
    assert detect_split(root / "test_images" / "cat.png", root=root) == "test"
    # Parent path outside root ("test_workspace") must not trigger false split tagging
    assert detect_split(root / "unlabeled" / "cat.png", root=root) is None


def test_audit_detects_cross_split_leakage_and_within_split_duplicates(tmp_path: Path) -> None:
    train_dir = tmp_path / "dataset" / "train"
    val_dir = tmp_path / "dataset" / "val"
    test_dir = tmp_path / "dataset" / "test"
    for d in (train_dir, val_dir, test_dir):
        d.mkdir(parents=True)

    leaked_bytes = make_png(224, 224, extra_payload=b"shared-sample")
    (train_dir / "img_001.png").write_bytes(leaked_bytes)
    (test_dir / "img_999.png").write_bytes(leaked_bytes)

    dup_bytes = make_png(256, 256, extra_payload=b"train-only-dup")
    (train_dir / "dup_a.png").write_bytes(dup_bytes)
    (train_dir / "dup_b.png").write_bytes(dup_bytes)

    (val_dir / "unique.png").write_bytes(make_png(300, 200, extra_payload=b"val-unique"))

    report = audit_paths([tmp_path / "dataset"])
    assert report.summary.total_files == 5
    assert report.summary.valid_images == 5
    assert report.summary.duplicate_groups == 2
    assert report.summary.duplicate_files == 4
    assert report.summary.split_leakage_groups == 1
    assert report.summary.split_counts == {"test": 1, "train": 3, "val": 1}

    issue_kinds = {i.kind for i in report.issues}
    assert IssueKind.SPLIT_LEAKAGE in issue_kinds
    assert IssueKind.DUPLICATE in issue_kinds


def test_audit_flags_tiny_oversized_aspect_ratio_and_gps_leaks(tmp_path: Path) -> None:
    (tmp_path / "tiny.png").write_bytes(make_png(16, 16))
    (tmp_path / "banner.png").write_bytes(make_png(1000, 100))
    (tmp_path / "huge.png").write_bytes(make_png(5000, 4000))
    (tmp_path / "gps_photo.jpg").write_bytes(
        make_jpeg(640, 480, exif_tiff=make_exif_tiff(include_gps=True))
    )
    (tmp_path / "clean_exif.jpg").write_bytes(
        make_jpeg(640, 480, exif_tiff=make_exif_tiff(include_gps=False))
    )

    thresholds = AuditThresholds(
        min_width=32,
        min_height=32,
        max_width=4096,
        max_height=4096,
        max_aspect_ratio=4.0,
        flag_exif=True,
    )
    report = audit_paths([tmp_path], thresholds=thresholds)
    assert report.summary.tiny_resolution == 1
    assert report.summary.extreme_aspect_ratios == 1
    assert report.summary.oversized_resolution == 1
    assert report.summary.gps_leaks == 1
    assert report.summary.exif_files == 2

    kinds = {i.kind for i in report.issues}
    assert IssueKind.TINY_RESOLUTION in kinds
    assert IssueKind.EXTREME_ASPECT_RATIO in kinds
    assert IssueKind.OVERSIZED_RESOLUTION in kinds
    assert IssueKind.GPS_LEAK in kinds
    assert IssueKind.EXIF_PRESENT in kinds


def test_audit_parallel_workers_matches_single_threaded(tmp_path: Path) -> None:
    for idx in range(40):
        (tmp_path / f"img_{idx:03d}.png").write_bytes(
            make_png(64 + idx, 64, extra_payload=f"p{idx}".encode())
        )
    # Add one duplicate pair
    dup = make_png(128, 128, extra_payload=b"dup")
    (tmp_path / "d1.png").write_bytes(dup)
    (tmp_path / "d2.png").write_bytes(dup)

    single = audit_paths([tmp_path], workers=1)
    multi = audit_paths([tmp_path], workers=4)
    assert single.summary.total_files == multi.summary.total_files == 42
    assert single.summary.duplicate_groups == multi.summary.duplicate_groups == 1
    assert single.summary.median_width == multi.summary.median_width
