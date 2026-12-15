"""Tests for pure-Python binary image header parsers."""

from __future__ import annotations

from pathlib import Path

from helpers import (
    make_bmp,
    make_exif_tiff,
    make_gif,
    make_jpeg,
    make_png,
    make_webp_vp8,
    make_webp_vp8l,
    make_webp_vp8x,
)
from img_audit.models import IssueKind
from img_audit.parsers import parse_image_header


def test_parse_valid_png_ihdr_and_exif(tmp_path: Path) -> None:
    tiff = make_exif_tiff(include_gps=True)
    p = tmp_path / "sample.png"
    p.write_bytes(make_png(512, 384, bit_depth=8, color_type=6, exif_tiff=tiff))

    rec = parse_image_header(p)
    assert rec.detected_format == "png"
    assert rec.width == 512
    assert rec.height == 384
    assert rec.bit_depth == 8
    assert rec.channels == 4
    assert rec.color_mode == "RGBA"
    assert rec.exif.present is True
    assert rec.exif.has_gps is True
    assert not rec.is_corrupt


def test_parse_corrupt_png_bad_crc_and_missing_iend(tmp_path: Path) -> None:
    bad_crc = tmp_path / "bad_crc.png"
    bad_crc.write_bytes(make_png(100, 100, corrupt_ihdr_crc=True))
    rec_crc = parse_image_header(bad_crc)
    assert IssueKind.CORRUPT in {i.kind for i in rec_crc.issues}

    no_iend = tmp_path / "truncated.png"
    no_iend.write_bytes(make_png(100, 100, include_iend=False))
    rec_trunc = parse_image_header(no_iend)
    assert IssueKind.TRUNCATED in {i.kind for i in rec_trunc.issues}


def test_parse_jpeg_baseline_and_progressive(tmp_path: Path) -> None:
    base = tmp_path / "baseline.jpg"
    base.write_bytes(make_jpeg(640, 480, sof_marker=0xC0, channels=3))
    rec_base = parse_image_header(base)
    assert rec_base.detected_format == "jpeg"
    assert rec_base.subtype == "SOF0 (baseline)"
    assert (rec_base.width, rec_base.height) == (640, 480)
    assert rec_base.color_mode == "RGB"
    assert not rec_base.is_corrupt

    prog = tmp_path / "progressive.jpeg"
    prog.write_bytes(make_jpeg(800, 600, sof_marker=0xC2, channels=1))
    rec_prog = parse_image_header(prog)
    assert rec_prog.subtype == "SOF2 (progressive)"
    assert (rec_prog.width, rec_prog.height) == (800, 600)
    assert rec_prog.color_mode == "L"
    assert not rec_prog.is_corrupt


def test_parse_jpeg_truncated_missing_eoi(tmp_path: Path) -> None:
    p = tmp_path / "cut.jpg"
    p.write_bytes(make_jpeg(200, 200, include_eoi=False))
    rec = parse_image_header(p)
    assert (rec.width, rec.height) == (200, 200)
    assert IssueKind.TRUNCATED in {i.kind for i in rec.issues}


def test_parse_webp_vp8_vp8l_vp8x(tmp_path: Path) -> None:
    p_vp8 = tmp_path / "lossy.webp"
    p_vp8.write_bytes(make_webp_vp8(320, 240))
    r_vp8 = parse_image_header(p_vp8)
    assert r_vp8.detected_format == "webp"
    assert r_vp8.subtype == "VP8"
    assert (r_vp8.width, r_vp8.height) == (320, 240)
    assert not r_vp8.is_corrupt

    p_vp8l = tmp_path / "lossless.webp"
    p_vp8l.write_bytes(make_webp_vp8l(120, 80, alpha=True))
    r_vp8l = parse_image_header(p_vp8l)
    assert r_vp8l.subtype == "VP8L"
    assert (r_vp8l.width, r_vp8l.height) == (120, 80)
    assert r_vp8l.color_mode == "RGBA"
    assert not r_vp8l.is_corrupt

    p_vp8x = tmp_path / "extended.webp"
    p_vp8x.write_bytes(make_webp_vp8x(1024, 768, exif_tiff=make_exif_tiff(include_gps=True)))
    r_vp8x = parse_image_header(p_vp8x)
    assert r_vp8x.subtype == "VP8X"
    assert (r_vp8x.width, r_vp8x.height) == (1024, 768)
    assert r_vp8x.exif.has_gps is True
    assert not r_vp8x.is_corrupt


def test_parse_webp_truncated(tmp_path: Path) -> None:
    p = tmp_path / "trunc.webp"
    p.write_bytes(make_webp_vp8(320, 240, truncate_bytes=4))
    rec = parse_image_header(p)
    assert IssueKind.TRUNCATED in {i.kind for i in rec.issues}


def test_parse_gif_valid_and_truncated(tmp_path: Path) -> None:
    valid = tmp_path / "anim.gif"
    valid.write_bytes(make_gif(150, 90, version=b"GIF89a"))
    rec_valid = parse_image_header(valid)
    assert rec_valid.detected_format == "gif"
    assert rec_valid.subtype == "GIF89a"
    assert (rec_valid.width, rec_valid.height) == (150, 90)
    assert not rec_valid.is_corrupt

    trunc = tmp_path / "cut.gif"
    trunc.write_bytes(make_gif(150, 90, include_trailer=False))
    rec_trunc = parse_image_header(trunc)
    assert IssueKind.TRUNCATED in {i.kind for i in rec_trunc.issues}


def test_parse_bmp_info_core_topdown_and_truncated(tmp_path: Path) -> None:
    info = tmp_path / "info.bmp"
    info.write_bytes(make_bmp(64, 48, bpp=24, top_down=True))
    rec_info = parse_image_header(info)
    assert rec_info.detected_format == "bmp"
    assert (rec_info.width, rec_info.height) == (64, 48)
    assert rec_info.bit_depth == 24
    assert not rec_info.is_corrupt

    core = tmp_path / "core.bmp"
    core.write_bytes(make_bmp(32, 32, bpp=8, core_header=True))
    rec_core = parse_image_header(core)
    assert rec_core.subtype == "BITMAPCOREHEADER"
    assert (rec_core.width, rec_core.height) == (32, 32)

    trunc = tmp_path / "trunc.bmp"
    trunc.write_bytes(make_bmp(64, 48, truncate_bytes=8))
    rec_trunc = parse_image_header(trunc)
    assert IssueKind.TRUNCATED in {i.kind for i in rec_trunc.issues}


def test_extension_mismatch_and_empty_or_garbage_file(tmp_path: Path) -> None:
    disguised = tmp_path / "fake.jpg"
    disguised.write_bytes(make_png(128, 128))
    rec_mismatch = parse_image_header(disguised)
    assert rec_mismatch.detected_format == "png"
    assert IssueKind.EXTENSION_MISMATCH in {i.kind for i in rec_mismatch.issues}

    empty = tmp_path / "empty.png"
    empty.write_bytes(b"")
    rec_empty = parse_image_header(empty)
    assert IssueKind.CORRUPT in {i.kind for i in rec_empty.issues}

    garbage = tmp_path / "garbage.jpg"
    garbage.write_bytes(b"not an image at all 1234567890")
    rec_garbage = parse_image_header(garbage)
    assert IssueKind.CORRUPT in {i.kind for i in rec_garbage.issues}
