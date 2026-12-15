"""Data models for image inspection and dataset audit reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Severity levels for dataset audit findings."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class IssueKind(str, Enum):
    """Categories of findings emitted by the auditor."""

    CORRUPT = "corrupt"
    TRUNCATED = "truncated"
    EXTENSION_MISMATCH = "extension_mismatch"
    TINY_RESOLUTION = "tiny_resolution"
    OVERSIZED_RESOLUTION = "oversized_resolution"
    EXTREME_ASPECT_RATIO = "extreme_aspect_ratio"
    EXIF_PRESENT = "exif_present"
    GPS_LEAK = "gps_leak"
    DUPLICATE = "duplicate"
    SPLIT_LEAKAGE = "split_leakage"


@dataclass(slots=True)
class ExifInfo:
    """Parsed EXIF and GPS metadata summary."""

    present: bool = False
    byte_order: str | None = None
    make: str | None = None
    model: str | None = None
    software: str | None = None
    datetime: str | None = None
    orientation: int | None = None
    has_gps: bool = False
    gps_latitude: float | None = None
    gps_longitude: float | None = None
    gps_tags: list[str] = field(default_factory=list)
    tag_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize EXIF info into a JSON-safe dictionary."""
        data: dict[str, Any] = {
            "present": self.present,
            "has_gps": self.has_gps,
            "tag_count": self.tag_count,
        }
        if self.byte_order is not None:
            data["byte_order"] = self.byte_order
        if self.make is not None:
            data["make"] = self.make
        if self.model is not None:
            data["model"] = self.model
        if self.software is not None:
            data["software"] = self.software
        if self.datetime is not None:
            data["datetime"] = self.datetime
        if self.orientation is not None:
            data["orientation"] = self.orientation
        if self.gps_latitude is not None:
            data["gps_latitude"] = self.gps_latitude
        if self.gps_longitude is not None:
            data["gps_longitude"] = self.gps_longitude
        if self.gps_tags:
            data["gps_tags"] = list(self.gps_tags)
        return data


@dataclass(slots=True)
class Issue:
    """Single audit finding attached to a file or duplicate group."""

    kind: IssueKind
    severity: Severity
    message: str
    path: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding into a JSON-safe dictionary."""
        payload: dict[str, Any] = {
            "kind": self.kind.value,
            "severity": self.severity.value,
            "message": self.message,
        }
        if self.path is not None:
            payload["path"] = self.path
        if self.details:
            payload["details"] = self.details
        return payload


@dataclass(slots=True)
class ImageRecord:
    """Binary header inspection result for one file."""

    path: str
    extension: str
    size_bytes: int
    detected_format: str | None = None
    subtype: str | None = None
    width: int | None = None
    height: int | None = None
    bit_depth: int | None = None
    channels: int | None = None
    color_mode: str | None = None
    split: str | None = None
    sha256: str | None = None
    exif: ExifInfo = field(default_factory=ExifInfo)
    issues: list[Issue] = field(default_factory=list)

    @property
    def aspect_ratio(self) -> float | None:
        """Return width / height when both dimensions are positive."""
        if self.width and self.height and self.width > 0 and self.height > 0:
            return round(self.width / self.height, 4)
        return None

    @property
    def max_side_ratio(self) -> float | None:
        """Return max(width/height, height/width) >= 1.0."""
        if self.width and self.height and self.width > 0 and self.height > 0:
            return round(max(self.width / self.height, self.height / self.width), 4)
        return None

    @property
    def is_corrupt(self) -> bool:
        """Return True if the file has corrupt or truncated findings."""
        return any(issue.kind in (IssueKind.CORRUPT, IssueKind.TRUNCATED) for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record into a JSON-safe dictionary."""
        return {
            "path": self.path,
            "extension": self.extension,
            "size_bytes": self.size_bytes,
            "detected_format": self.detected_format,
            "subtype": self.subtype,
            "width": self.width,
            "height": self.height,
            "aspect_ratio": self.aspect_ratio,
            "bit_depth": self.bit_depth,
            "channels": self.channels,
            "color_mode": self.color_mode,
            "split": self.split,
            "sha256": self.sha256,
            "exif": self.exif.to_dict(),
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(slots=True)
class DuplicateGroup:
    """Group of files sharing an identical SHA-256 digest."""

    sha256: str
    size_bytes: int
    paths: list[str]
    splits: list[str] = field(default_factory=list)
    is_split_leakage: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize duplicate group into a JSON-safe dictionary."""
        return {
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "count": len(self.paths),
            "paths": list(self.paths),
            "splits": list(self.splits),
            "is_split_leakage": self.is_split_leakage,
        }


@dataclass(slots=True)
class AuditThresholds:
    """Configurable thresholds for dataset quality checks."""

    min_width: int = 32
    min_height: int = 32
    max_width: int | None = None
    max_height: int | None = None
    max_aspect_ratio: float = 4.0
    check_duplicates: bool = True
    hash_all: bool = False
    flag_exif: bool = False
    include_all_files: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize thresholds into a JSON-safe dictionary."""
        return {
            "min_width": self.min_width,
            "min_height": self.min_height,
            "max_width": self.max_width,
            "max_height": self.max_height,
            "max_aspect_ratio": self.max_aspect_ratio,
            "check_duplicates": self.check_duplicates,
            "hash_all": self.hash_all,
            "flag_exif": self.flag_exif,
            "include_all_files": self.include_all_files,
        }


@dataclass(slots=True)
class AuditSummary:
    """Aggregated counts and statistics across an audited dataset."""

    total_files: int = 0
    valid_images: int = 0
    corrupt_files: int = 0
    truncated_files: int = 0
    extension_mismatches: int = 0
    tiny_resolution: int = 0
    oversized_resolution: int = 0
    extreme_aspect_ratios: int = 0
    exif_files: int = 0
    gps_leaks: int = 0
    duplicate_groups: int = 0
    duplicate_files: int = 0
    split_leakage_groups: int = 0
    total_bytes: int = 0
    elapsed_seconds: float = 0.0
    files_per_second: float = 0.0
    format_counts: dict[str, int] = field(default_factory=dict)
    split_counts: dict[str, int] = field(default_factory=dict)
    min_width: int | None = None
    max_width: int | None = None
    median_width: int | None = None
    min_height: int | None = None
    max_height: int | None = None
    median_height: int | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize summary into a JSON-safe dictionary."""
        return {
            "total_files": self.total_files,
            "valid_images": self.valid_images,
            "corrupt_files": self.corrupt_files,
            "truncated_files": self.truncated_files,
            "extension_mismatches": self.extension_mismatches,
            "tiny_resolution": self.tiny_resolution,
            "oversized_resolution": self.oversized_resolution,
            "extreme_aspect_ratios": self.extreme_aspect_ratios,
            "exif_files": self.exif_files,
            "gps_leaks": self.gps_leaks,
            "duplicate_groups": self.duplicate_groups,
            "duplicate_files": self.duplicate_files,
            "split_leakage_groups": self.split_leakage_groups,
            "total_bytes": self.total_bytes,
            "elapsed_seconds": round(self.elapsed_seconds, 4),
            "files_per_second": round(self.files_per_second, 1),
            "format_counts": dict(self.format_counts),
            "split_counts": dict(self.split_counts),
            "dimensions": {
                "min_width": self.min_width,
                "max_width": self.max_width,
                "median_width": self.median_width,
                "min_height": self.min_height,
                "max_height": self.max_height,
                "median_height": self.median_height,
            },
        }


@dataclass(slots=True)
class AuditReport:
    """Complete dataset audit report."""

    roots: list[str]
    thresholds: AuditThresholds
    summary: AuditSummary
    issues: list[Issue] = field(default_factory=list)
    duplicates: list[DuplicateGroup] = field(default_factory=list)
    records: list[ImageRecord] = field(default_factory=list)

    def to_dict(self, include_records: bool = False) -> dict[str, Any]:
        """Serialize report into a JSON-safe dictionary."""
        payload: dict[str, Any] = {
            "roots": list(self.roots),
            "thresholds": self.thresholds.to_dict(),
            "summary": self.summary.to_dict(),
            "duplicates": [group.to_dict() for group in self.duplicates],
            "issues": [issue.to_dict() for issue in self.issues],
        }
        if include_records:
            payload["records"] = [rec.to_dict() for rec in self.records]
        return payload
