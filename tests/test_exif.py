"""Tests for pure-Python EXIF/TIFF and GPS IFD privacy leak detection."""

from __future__ import annotations

from pathlib import Path

from helpers import make_exif_tiff, make_jpeg
from img_audit.exif import parse_exif_tiff
from img_audit.parsers import parse_image_header


def test_exif_little_endian_with_gps_coordinates() -> None:
    tiff = make_exif_tiff(
        endian="<",
        make="Apple",
        model="iPhone 15 Pro",
        software="17.4",
        include_gps=True,
    )
    info = parse_exif_tiff(b"Exif\x00\x00" + tiff)
    assert info.present is True
    assert info.byte_order == "little"
    assert info.make == "Apple"
    assert info.model == "iPhone 15 Pro"
    assert info.software == "17.4"
    assert info.orientation == 1
    assert info.has_gps is True
    assert info.gps_latitude is not None
    assert info.gps_longitude is not None
    assert abs(info.gps_latitude - 37.7749) < 1e-4
    assert abs(info.gps_longitude - (-122.4194)) < 1e-4
    assert "GPSLatitude" in info.gps_tags


def test_exif_big_endian_southern_eastern_hemisphere() -> None:
    tiff = make_exif_tiff(
        endian=">",
        make="Nikon",
        model="Z8",
        include_gps=True,
        lat_dms=((33, 1), (52, 1), (768, 100)),
        lat_ref="S",
        lon_dms=((151, 1), (12, 1), (3348, 100)),
        lon_ref="E",
    )
    info = parse_exif_tiff(tiff)
    assert info.present is True
    assert info.byte_order == "big"
    assert info.make == "Nikon"
    assert info.has_gps is True
    assert info.gps_latitude is not None and info.gps_latitude < 0
    assert info.gps_longitude is not None and info.gps_longitude > 0


def test_exif_without_gps() -> None:
    tiff = make_exif_tiff(include_gps=False)
    info = parse_exif_tiff(tiff)
    assert info.present is True
    assert info.has_gps is False
    assert info.gps_latitude is None
    assert info.gps_longitude is None


def test_malformed_exif_does_not_crash(tmp_path: Path) -> None:
    # Malformed TIFF header with out-of-bounds IFD offset
    bad_tiff = b"II\x2a\x00\xff\xff\xff\xff"
    info = parse_exif_tiff(bad_tiff)
    assert info.present is True
    assert info.has_gps is False
    assert info.tag_count == 0

    # Embedded inside JPEG APP1
    p = tmp_path / "weird_exif.jpg"
    p.write_bytes(make_jpeg(128, 128, exif_tiff=bad_tiff))
    rec = parse_image_header(p)
    assert (rec.width, rec.height) == (128, 128)
    assert not rec.is_corrupt
