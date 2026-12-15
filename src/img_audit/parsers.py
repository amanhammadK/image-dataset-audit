"""Zero-dependency binary image header parsers for PNG, JPEG, WebP, GIF, and BMP."""

from __future__ import annotations

import os
import struct
import zlib
from pathlib import Path
from typing import BinaryIO

from img_audit.exif import merge_exif, parse_exif_tiff
from img_audit.models import ImageRecord, Issue, IssueKind, Severity

EXTENSION_TO_FORMAT: dict[str, str] = {
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".jpe": "jpeg",
    ".jfif": "jpeg",
    ".webp": "webp",
    ".gif": "gif",
    ".bmp": "bmp",
    ".dib": "bmp",
}

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(EXTENSION_TO_FORMAT.keys())

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_COLOR_TYPES: dict[int, tuple[str, int]] = {
    0: ("L", 1),
    2: ("RGB", 3),
    3: ("P", 1),
    4: ("LA", 2),
    6: ("RGBA", 4),
}

_JPEG_SOF_MARKERS: dict[int, str] = {
    0xC0: "SOF0 (baseline)",
    0xC1: "SOF1 (extended)",
    0xC2: "SOF2 (progressive)",
    0xC3: "SOF3 (lossless)",
    0xC5: "SOF5",
    0xC6: "SOF6",
    0xC7: "SOF7",
    0xC9: "SOF9 (arithmetic baseline)",
    0xCA: "SOF10 (arithmetic progressive)",
    0xCB: "SOF11",
    0xCD: "SOF13",
    0xCE: "SOF14",
    0xCF: "SOF15",
}

_JPEG_STANDALONE_MARKERS: frozenset[int] = frozenset(
    {0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9}
)

_MAX_CHUNKS = 10000
_MAX_EXIF_BYTES = 512 * 1024


def sniff_format(magic: bytes) -> str | None:
    """Identify image format solely from leading magic bytes."""
    if len(magic) >= 8 and magic[:8] == _PNG_SIGNATURE:
        return "png"
    if len(magic) >= 2 and magic[:2] == b"\xff\xd8":
        return "jpeg"
    if len(magic) >= 12 and magic[:4] == b"RIFF" and magic[8:12] == b"WEBP":
        return "webp"
    if len(magic) >= 6 and magic[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(magic) >= 2 and magic[:2] == b"BM":
        return "bmp"
    return None


def _add_issue(
    record: ImageRecord,
    kind: IssueKind,
    severity: Severity,
    message: str,
    **details: object,
) -> None:
    record.issues.append(
        Issue(
            kind=kind,
            severity=severity,
            message=message,
            path=record.path,
            details=dict(details),
        )
    )


def _parse_png(fh: BinaryIO, file_size: int, record: ImageRecord) -> None:
    """Parse PNG IHDR chunk, verify IHDR CRC, check chunk structure/IEND, and parse eXIf."""
    if file_size < 33:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"PNG file too short for IHDR header ({file_size} bytes)",
        )
        return

    fh.seek(8)
    ihdr_raw = fh.read(25)
    if len(ihdr_raw) < 25:
        _add_issue(record, IssueKind.TRUNCATED, Severity.ERROR, "Truncated PNG IHDR chunk")
        return

    chunk_len, chunk_type = struct.unpack(">I4s", ihdr_raw[:8])
    if chunk_type != b"IHDR" or chunk_len != 13:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"Invalid PNG first chunk: expected 13-byte IHDR, "
            f"got {chunk_type!r} ({chunk_len} bytes)",
        )
        return

    width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
        ">IIBBBBB", ihdr_raw[8:21]
    )
    stored_crc = struct.unpack(">I", ihdr_raw[21:25])[0]
    computed_crc = zlib.crc32(ihdr_raw[4:21]) & 0xFFFFFFFF

    if width == 0 or height == 0:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"PNG has zero dimension ({width}x{height})",
        )
    else:
        record.width = width
        record.height = height

    record.bit_depth = bit_depth
    if color_type in _PNG_COLOR_TYPES:
        mode, channels = _PNG_COLOR_TYPES[color_type]
        record.color_mode = mode
        record.channels = channels
    else:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"Invalid PNG color type ({color_type})",
        )

    record.subtype = "interlaced" if interlace else "standard"

    if compression != 0 or filter_method != 0:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"Invalid PNG compression/filter method ({compression}/{filter_method})",
        )

    if stored_crc != computed_crc:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            "PNG IHDR CRC32 checksum mismatch",
            expected_crc=f"0x{computed_crc:08X}",
            actual_crc=f"0x{stored_crc:08X}",
        )

    # Walk remaining chunks via seek to verify truncation, IEND, and optional eXIf chunk.
    offset = 33
    saw_iend = False
    for _ in range(_MAX_CHUNKS):
        if offset == file_size:
            break
        if offset + 8 > file_size:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                f"Truncated PNG chunk header at offset {offset}",
            )
            return
        fh.seek(offset)
        hdr = fh.read(8)
        c_len, c_type = struct.unpack(">I4s", hdr)
        next_offset = offset + 12 + c_len
        if next_offset > file_size:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                f"Truncated PNG {c_type.decode('ascii', errors='replace')} chunk "
                f"(expected {next_offset} bytes, file is {file_size} bytes)",
            )
            return

        if c_type == b"eXIf" and 8 <= c_len <= _MAX_EXIF_BYTES:
            exif_payload = fh.read(c_len)
            record.exif = merge_exif(record.exif, parse_exif_tiff(exif_payload))
        elif c_type == b"IEND":
            saw_iend = True
            break

        offset = next_offset

    if not saw_iend:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            "PNG missing IEND terminator chunk",
        )


def _parse_jpeg(fh: BinaryIO, file_size: int, record: ImageRecord) -> None:
    """Parse JPEG SOF0/SOF2 dimensions, APP1 EXIF/GPS metadata, and EOI truncation."""
    if file_size < 4:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"JPEG file too short ({file_size} bytes)",
        )
        return

    fh.seek(2)
    saw_sof = False
    saw_sos = False
    saw_eoi = False

    for _ in range(_MAX_CHUNKS):
        pos = fh.tell()
        if pos >= file_size:
            break

        # Advance to next 0xFF marker prefix
        b = fh.read(1)
        if not b:
            break
        if b != b"\xff":
            _add_issue(
                record,
                IssueKind.CORRUPT,
                Severity.ERROR,
                f"Invalid JPEG marker byte 0x{b[0]:02X} at offset {pos}",
            )
            return

        # Skip fill 0xFF bytes per JPEG spec
        marker_byte = fh.read(1)
        while marker_byte == b"\xff":
            marker_byte = fh.read(1)
        if not marker_byte:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                "Truncated JPEG marker at EOF",
            )
            return

        marker = marker_byte[0]
        if marker == 0x00:
            continue
        if marker == 0xD9:  # EOI
            saw_eoi = True
            break
        if marker in _JPEG_STANDALONE_MARKERS:
            continue

        if marker == 0xDA:  # SOS (Start of Scan)
            saw_sos = True
            # Verify EOI near the end of file without decoding compressed scan data
            tail_start = max(0, file_size - 64)
            fh.seek(tail_start)
            tail = fh.read(file_size - tail_start).rstrip(b"\x00")
            if b"\xff\xd9" in tail:
                saw_eoi = True
            break

        # Length-prefixed segment
        len_bytes = fh.read(2)
        if len(len_bytes) < 2:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                f"Truncated JPEG segment length for marker 0xFF{marker:02X}",
            )
            return

        seg_len = struct.unpack(">H", len_bytes)[0]
        if seg_len < 2:
            _add_issue(
                record,
                IssueKind.CORRUPT,
                Severity.ERROR,
                f"Invalid JPEG segment length {seg_len} for marker 0xFF{marker:02X}",
            )
            return

        payload_len = seg_len - 2
        payload_start = fh.tell()
        if payload_start + payload_len > file_size:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                f"Truncated JPEG segment 0xFF{marker:02X} "
                f"(needs {payload_start + payload_len} bytes, file is {file_size} bytes)",
            )
            return

        if marker in _JPEG_SOF_MARKERS and not saw_sof:
            if payload_len < 6:
                _add_issue(
                    record,
                    IssueKind.CORRUPT,
                    Severity.ERROR,
                    f"Truncated JPEG SOF marker payload ({payload_len} bytes)",
                )
                return
            sof_data = fh.read(6)
            precision, height, width, num_components = struct.unpack(">BHHB", sof_data)
            saw_sof = True
            record.subtype = _JPEG_SOF_MARKERS[marker]
            record.bit_depth = precision
            record.channels = num_components
            if num_components == 1:
                record.color_mode = "L"
            elif num_components == 3:
                record.color_mode = "RGB"
            elif num_components == 4:
                record.color_mode = "CMYK"
            if width == 0 or height == 0:
                _add_issue(
                    record,
                    IssueKind.CORRUPT,
                    Severity.ERROR,
                    f"JPEG SOF has zero dimension ({width}x{height})",
                )
            else:
                record.width = width
                record.height = height
            fh.seek(payload_start + payload_len)
        elif marker == 0xE1:  # APP1 (potential EXIF)
            if payload_len >= 14:
                prefix = fh.read(6)
                if prefix == b"Exif\x00\x00":
                    exif_bytes = prefix + fh.read(min(payload_len - 6, _MAX_EXIF_BYTES))
                    record.exif = merge_exif(record.exif, parse_exif_tiff(exif_bytes))
            fh.seek(payload_start + payload_len)
        else:
            fh.seek(payload_start + payload_len)

    if not saw_sof:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            "JPEG missing SOF frame header",
        )
    elif not saw_sos and not saw_eoi:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            "JPEG missing SOS scan data and EOI terminator",
        )
    elif not saw_eoi:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            "JPEG missing EOI marker (0xFFD9)",
        )


def _parse_webp(fh: BinaryIO, file_size: int, record: ImageRecord) -> None:
    """Parse WebP RIFF container (VP8, VP8L, VP8X) and optional EXIF chunk."""
    if file_size < 20:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"WebP file too short ({file_size} bytes)",
        )
        return

    fh.seek(0)
    riff_hdr = fh.read(12)
    riff_size = struct.unpack("<I", riff_hdr[4:8])[0]
    expected_size = riff_size + 8
    if file_size < expected_size:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"WebP file truncated (RIFF declares {expected_size} bytes, actual {file_size} bytes)",
        )

    offset = 12
    saw_dimensions = False

    for _ in range(_MAX_CHUNKS):
        if offset + 8 > file_size:
            break
        fh.seek(offset)
        chunk_hdr = fh.read(8)
        fourcc = chunk_hdr[:4]
        chunk_size = struct.unpack("<I", chunk_hdr[4:8])[0]
        payload_start = offset + 8
        if payload_start + chunk_size > file_size:
            _add_issue(
                record,
                IssueKind.TRUNCATED,
                Severity.ERROR,
                f"Truncated WebP {fourcc.decode('ascii', errors='replace')} chunk",
            )
            break

        if fourcc == b"VP8 " and not saw_dimensions:
            if chunk_size < 10:
                _add_issue(
                    record, IssueKind.CORRUPT, Severity.ERROR, "Truncated WebP VP8 bitstream"
                )
            else:
                vp8 = fh.read(10)
                if vp8[3:6] != b"\x9d\x01\x2a":
                    _add_issue(
                        record,
                        IssueKind.CORRUPT,
                        Severity.ERROR,
                        "Invalid WebP VP8 start code",
                    )
                else:
                    raw_w, raw_h = struct.unpack("<HH", vp8[6:10])
                    record.width = raw_w & 0x3FFF
                    record.height = raw_h & 0x3FFF
                    record.subtype = "VP8"
                    record.channels = 3
                    record.color_mode = "RGB"
                    record.bit_depth = 8
                    saw_dimensions = True

        elif fourcc == b"VP8L" and not saw_dimensions:
            if chunk_size < 5:
                _add_issue(
                    record, IssueKind.CORRUPT, Severity.ERROR, "Truncated WebP VP8L bitstream"
                )
            else:
                vp8l = fh.read(5)
                if vp8l[0] != 0x2F:
                    _add_issue(
                        record,
                        IssueKind.CORRUPT,
                        Severity.ERROR,
                        f"Invalid WebP VP8L signature byte 0x{vp8l[0]:02X}",
                    )
                else:
                    bits = struct.unpack("<I", vp8l[1:5])[0]
                    record.width = (bits & 0x3FFF) + 1
                    record.height = ((bits >> 14) & 0x3FFF) + 1
                    has_alpha = bool((bits >> 28) & 1)
                    record.subtype = "VP8L"
                    record.channels = 4 if has_alpha else 3
                    record.color_mode = "RGBA" if has_alpha else "RGB"
                    record.bit_depth = 8
                    saw_dimensions = True

        elif fourcc == b"VP8X" and not saw_dimensions:
            if chunk_size < 10:
                _add_issue(record, IssueKind.CORRUPT, Severity.ERROR, "Truncated WebP VP8X chunk")
            else:
                vp8x = fh.read(10)
                flags = vp8x[0]
                has_alpha = bool(flags & 0x10)
                record.width = int.from_bytes(vp8x[4:7], "little") + 1
                record.height = int.from_bytes(vp8x[7:10], "little") + 1
                record.subtype = "VP8X"
                record.channels = 4 if has_alpha else 3
                record.color_mode = "RGBA" if has_alpha else "RGB"
                record.bit_depth = 8
                saw_dimensions = True

        elif fourcc == b"EXIF" and 8 <= chunk_size <= _MAX_EXIF_BYTES:
            exif_payload = fh.read(chunk_size)
            record.exif = merge_exif(record.exif, parse_exif_tiff(exif_payload))

        # RIFF chunks are padded to even byte lengths
        offset = payload_start + chunk_size + (chunk_size & 1)

    if (not saw_dimensions or not record.width or not record.height) and not record.is_corrupt:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            "WebP missing valid VP8/VP8L/VP8X header chunk",
        )


def _parse_gif(fh: BinaryIO, file_size: int, record: ImageRecord) -> None:
    """Parse GIF87a/GIF89a Logical Screen Descriptor and check trailer byte."""
    if file_size < 14:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"GIF file too short ({file_size} bytes)",
        )
        return

    fh.seek(0)
    hdr = fh.read(13)
    version = hdr[:6].decode("ascii", errors="replace")
    width, height, packed = struct.unpack("<HHB", hdr[6:11])
    record.subtype = version
    record.channels = 1
    record.color_mode = "P"
    record.bit_depth = ((packed >> 4) & 0x07) + 1

    if width == 0 or height == 0:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"GIF has zero dimension ({width}x{height})",
        )
    else:
        record.width = width
        record.height = height

    # Verify GIF trailer byte 0x3B at end of file
    tail_start = max(13, file_size - 16)
    fh.seek(tail_start)
    tail = fh.read(file_size - tail_start).rstrip(b"\x00")
    if not tail.endswith(b"\x3b"):
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            "GIF missing 0x3B trailer byte",
        )


def _parse_bmp(fh: BinaryIO, file_size: int, record: ImageRecord) -> None:
    """Parse BMP file header and DIB header (CORE/INFO/V2/V3/V4/V5)."""
    if file_size < 26:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"BMP file too short ({file_size} bytes)",
        )
        return

    fh.seek(0)
    hdr = fh.read(54)
    declared_size = struct.unpack("<I", hdr[2:6])[0]
    pixel_offset = struct.unpack("<I", hdr[10:14])[0]
    dib_size = struct.unpack("<I", hdr[14:18])[0]

    if declared_size > file_size:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"BMP file truncated (header declares {declared_size} bytes, actual {file_size} bytes)",
        )

    if pixel_offset > file_size:
        _add_issue(
            record,
            IssueKind.TRUNCATED,
            Severity.ERROR,
            f"BMP pixel data offset ({pixel_offset}) exceeds file size ({file_size})",
        )

    if dib_size == 12:
        width, height, _planes, bpp = struct.unpack("<HHHH", hdr[18:26])
        record.subtype = "BITMAPCOREHEADER"
    elif dib_size >= 40 and len(hdr) >= 30:
        width, raw_height, _planes, bpp = struct.unpack("<iiHH", hdr[18:30])
        height = abs(raw_height)
        dib_names = {
            40: "BITMAPINFOHEADER",
            52: "BITMAPV2INFOHEADER",
            56: "BITMAPV3INFOHEADER",
            108: "BITMAPV4HEADER",
            124: "BITMAPV5HEADER",
        }
        record.subtype = dib_names.get(dib_size, f"DIB({dib_size})")
    else:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"Unsupported or truncated BMP DIB header (size={dib_size})",
        )
        return

    if width <= 0 or height <= 0:
        _add_issue(
            record,
            IssueKind.CORRUPT,
            Severity.ERROR,
            f"BMP has non-positive dimension ({width}x{height})",
        )
    else:
        record.width = width
        record.height = height

    record.bit_depth = bpp
    if bpp <= 8:
        record.channels = 1
        record.color_mode = "P" if bpp <= 8 else "L"
    elif bpp == 24:
        record.channels = 3
        record.color_mode = "RGB"
    elif bpp == 32:
        record.channels = 4
        record.color_mode = "RGBA"
    elif bpp == 16:
        record.channels = 3
        record.color_mode = "RGB"


def parse_image_header(path: str | Path, split: str | None = None) -> ImageRecord:
    """Inspect a single image file using pure-Python binary header parsing."""
    file_path = Path(path)
    ext = file_path.suffix.lower()
    try:
        file_size = os.path.getsize(file_path)
    except OSError as exc:
        record = ImageRecord(path=str(file_path), extension=ext, size_bytes=0, split=split)
        _add_issue(record, IssueKind.CORRUPT, Severity.ERROR, f"Unable to stat file: {exc}")
        return record

    record = ImageRecord(
        path=str(file_path),
        extension=ext,
        size_bytes=file_size,
        split=split,
    )

    if file_size == 0:
        _add_issue(record, IssueKind.CORRUPT, Severity.ERROR, "Empty file (0 bytes)")
        return record

    try:
        with open(file_path, "rb") as fh:
            magic = fh.read(16)
            detected = sniff_format(magic)
            record.detected_format = detected

            if detected is None:
                _add_issue(
                    record,
                    IssueKind.CORRUPT,
                    Severity.ERROR,
                    "Unrecognized image magic bytes",
                    magic_hex=magic[:8].hex(),
                )
                return record

            expected_format = EXTENSION_TO_FORMAT.get(ext)
            if expected_format is not None and expected_format != detected:
                _add_issue(
                    record,
                    IssueKind.EXTENSION_MISMATCH,
                    Severity.WARNING,
                    f"Extension '{ext}' implies {expected_format.upper()}, "
                    f"but magic bytes are {detected.upper()}",
                    expected_format=expected_format,
                    detected_format=detected,
                )

            if detected == "png":
                _parse_png(fh, file_size, record)
            elif detected == "jpeg":
                _parse_jpeg(fh, file_size, record)
            elif detected == "webp":
                _parse_webp(fh, file_size, record)
            elif detected == "gif":
                _parse_gif(fh, file_size, record)
            elif detected == "bmp":
                _parse_bmp(fh, file_size, record)
    except OSError as exc:
        _add_issue(record, IssueKind.CORRUPT, Severity.ERROR, f"I/O error reading file: {exc}")

    return record
