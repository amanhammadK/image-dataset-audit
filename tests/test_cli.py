"""Tests for the img-audit CLI subcommands, exit codes, and report formats."""

from __future__ import annotations

import json
from pathlib import Path

from helpers import make_exif_tiff, make_jpeg, make_png
from img_audit.cli import main


def test_cli_scan_json_and_markdown_outputs(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "ds"
    (ds / "train").mkdir(parents=True)
    (ds / "val").mkdir(parents=True)

    sample = make_png(128, 128, extra_payload=b"leak")
    (ds / "train" / "a.png").write_bytes(sample)
    (ds / "val" / "b.png").write_bytes(sample)
    (ds / "train" / "gps.jpg").write_bytes(
        make_jpeg(256, 256, exif_tiff=make_exif_tiff(include_gps=True))
    )

    rc = main(["scan", str(ds), "--format", "json", "--include-records"])
    assert rc == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["summary"]["total_files"] == 3
    assert payload["summary"]["split_leakage_groups"] == 1
    assert payload["summary"]["gps_leaks"] == 1
    assert len(payload["records"]) == 3

    md_out = tmp_path / "health_card.md"
    rc_md = main(["scan", str(ds), "--format", "markdown", "--output", str(md_out)])
    assert rc_md == 0
    md_text = md_out.read_text(encoding="utf-8")
    assert "# Image Dataset Health Card" in md_text
    assert "Cross-split duplicate leakage" in md_text
    assert "EXIF GPS privacy leaks" in md_text


def test_cli_scan_fail_on_and_strict_exit_codes(tmp_path: Path, capsys) -> None:
    clean_dir = tmp_path / "clean"
    clean_dir.mkdir()
    (clean_dir / "ok.png").write_bytes(make_png(128, 128))

    assert main(["scan", str(clean_dir), "--strict"]) == 0
    capsys.readouterr()

    bad_dir = tmp_path / "bad"
    bad_dir.mkdir()
    (bad_dir / "broken.png").write_bytes(make_png(128, 128, include_iend=False))

    assert main(["scan", str(bad_dir), "--strict"]) == 1
    assert main(["scan", str(bad_dir), "--fail-on", "corrupt"]) == 1
    assert main(["scan", str(bad_dir), "--fail-on", "gps"]) == 0
    capsys.readouterr()


def test_cli_scan_missing_path_returns_exit_code_2(tmp_path: Path, capsys) -> None:
    rc = main(["scan", str(tmp_path / "does_not_exist")])
    assert rc == 2
    err = capsys.readouterr().err
    assert "path not found" in err


def test_cli_inspect_subcommand(tmp_path: Path, capsys) -> None:
    img = tmp_path / "photo.jpg"
    img.write_bytes(make_jpeg(320, 240, exif_tiff=make_exif_tiff(include_gps=True)))

    rc = main(["inspect", str(img), "--format", "json"])
    assert rc == 1  # GPS leak is an ERROR finding
    data = json.loads(capsys.readouterr().out)
    assert data["detected_format"] == "jpeg"
    assert data["width"] == 320
    assert data["height"] == 240
    assert data["exif"]["has_gps"] is True
    assert data["sha256"] is not None

    clean = tmp_path / "clean.png"
    clean.write_bytes(make_png(100, 100))
    rc_clean = main(["inspect", str(clean)])
    assert rc_clean == 0
    out_text = capsys.readouterr().out
    assert "Format      : PNG" in out_text
    assert "Dimensions  : 100x100" in out_text


def test_cli_duplicates_subcommand_leakage_only(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "ds"
    (ds / "train").mkdir(parents=True)
    (ds / "test").mkdir(parents=True)

    dup_internal = make_png(64, 64, extra_payload=b"internal")
    (ds / "train" / "t1.png").write_bytes(dup_internal)
    (ds / "train" / "t2.png").write_bytes(dup_internal)

    dup_leak = make_png(64, 64, extra_payload=b"cross-split")
    (ds / "train" / "x1.png").write_bytes(dup_leak)
    (ds / "test" / "x2.png").write_bytes(dup_leak)

    rc = main(["duplicates", str(ds), "--leakage-only", "--format", "json", "--fail-on", "leakage"])
    assert rc == 1
    data = json.loads(capsys.readouterr().out)
    assert data["duplicate_groups"] == 1
    assert data["split_leakage_groups"] == 1
    assert data["groups"][0]["splits"] == ["test", "train"]
