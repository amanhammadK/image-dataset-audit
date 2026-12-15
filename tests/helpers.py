"""Binary image fixture builders (zero third-party dependencies)."""

from __future__ import annotations

import struct
import zlib


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def make_png(
    width: int = 128,
    height: int = 96,
    *,
    bit_depth: int = 8,
    color_type: int = 2,
    interlace: int = 0,
    include_iend: bool = True,
    corrupt_ihdr_crc: bool = False,
    exif_tiff: bytes | None = None,
    extra_payload: bytes = b"",
) -> bytes:
    """Build a minimal spec-compliant PNG binary."""
    ihdr_data = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, interlace)
    ihdr = _png_chunk(b"IHDR", ihdr_data)
    if corrupt_ihdr_crc:
        ihdr = ihdr[:-1] + bytes([ihdr[-1] ^ 0xFF])

    chunks = [b"\x89PNG\r\n\x1a\n", ihdr]
    if exif_tiff is not None:
        chunks.append(_png_chunk(b"eXIf", exif_tiff))
    idat_body = zlib.compress(b"\x00\x00\x00\x00" + extra_payload)
    chunks.append(_png_chunk(b"IDAT", idat_body))
    if include_iend:
        chunks.append(_png_chunk(b"IEND", b""))
    return b"".join(chunks)


def make_exif_tiff(
    *,
    endian: str = "<",
    make: str | None = "Canon",
    model: str | None = "EOS R5",
    software: str | None = None,
    include_gps: bool = False,
    lat_dms: tuple[tuple[int, int], tuple[int, int], tuple[int, int]] = (
        (37, 1),
        (46, 1),
        (2964, 100),
    ),
    lat_ref: str = "N",
    lon_dms: tuple[tuple[int, int], tuple[int, int], tuple[int, int]] = (
        (122, 1),
        (25, 1),
        (984, 100),
    ),
    lon_ref: str = "W",
) -> bytes:
    """Build a genuine TIFF/EXIF binary block with optional GPSInfo IFD."""
    bom = b"II" if endian == "<" else b"MM"
    header = bom + struct.pack(f"{endian}HI", 42, 8)

    ifd0_entries: list[tuple[int, int, int, bytes]] = []
    if make is not None:
        raw = make.encode("ascii") + b"\x00"
        ifd0_entries.append((0x010F, 2, len(raw), raw))
    if model is not None:
        raw = model.encode("ascii") + b"\x00"
        ifd0_entries.append((0x0110, 2, len(raw), raw))
    if software is not None:
        raw = software.encode("ascii") + b"\x00"
        ifd0_entries.append((0x0131, 2, len(raw), raw))
    ifd0_entries.append((0x0112, 3, 1, struct.pack(f"{endian}H", 1)))

    # Reserve slot for GPS IFD pointer if requested
    if include_gps:
        ifd0_entries.append((0x8825, 4, 1, b"\x00\x00\x00\x00"))

    ifd0_size = 2 + len(ifd0_entries) * 12 + 4
    data_cursor = 8 + ifd0_size
    extra_blobs: list[bytes] = []

    encoded_ifd0 = bytearray(struct.pack(f"{endian}H", len(ifd0_entries)))
    gps_pointer_pos: int | None = None

    for tag, field_type, count, raw in ifd0_entries:
        if tag == 0x8825:
            gps_pointer_pos = len(encoded_ifd0) + 8
            encoded_ifd0.extend(struct.pack(f"{endian}HHII", tag, field_type, count, 0))
            continue
        if len(raw) <= 4:
            padded = raw.ljust(4, b"\x00")
            encoded_ifd0.extend(struct.pack(f"{endian}HHI", tag, field_type, count) + padded)
        else:
            encoded_ifd0.extend(struct.pack(f"{endian}HHII", tag, field_type, count, data_cursor))
            extra_blobs.append(raw)
            data_cursor += len(raw)
    encoded_ifd0.extend(struct.pack(f"{endian}I", 0))  # next IFD offset = 0

    tiff = bytearray(header + encoded_ifd0 + b"".join(extra_blobs))

    if include_gps and gps_pointer_pos is not None:
        gps_ifd_offset = len(tiff)
        struct.pack_into(f"{endian}I", tiff, 8 + gps_pointer_pos, gps_ifd_offset)

        gps_entries: list[tuple[int, int, int, bytes]] = [
            (0x0001, 2, 2, lat_ref.encode("ascii") + b"\x00"),
            (
                0x0002,
                5,
                3,
                b"".join(struct.pack(f"{endian}II", n, d) for n, d in lat_dms),
            ),
            (0x0003, 2, 2, lon_ref.encode("ascii") + b"\x00"),
            (
                0x0004,
                5,
                3,
                b"".join(struct.pack(f"{endian}II", n, d) for n, d in lon_dms),
            ),
        ]
        gps_ifd_size = 2 + len(gps_entries) * 12 + 4
        gps_data_cursor = gps_ifd_offset + gps_ifd_size
        gps_blobs: list[bytes] = []
        encoded_gps = bytearray(struct.pack(f"{endian}H", len(gps_entries)))
        for tag, field_type, count, raw in gps_entries:
            if len(raw) <= 4:
                padded = raw.ljust(4, b"\x00")
                encoded_gps.extend(struct.pack(f"{endian}HHI", tag, field_type, count) + padded)
            else:
                encoded_gps.extend(
                    struct.pack(f"{endian}HHII", tag, field_type, count, gps_data_cursor)
                )
                gps_blobs.append(raw)
                gps_data_cursor += len(raw)
        encoded_gps.extend(struct.pack(f"{endian}I", 0))
        tiff.extend(encoded_gps)
        tiff.extend(b"".join(gps_blobs))

    return bytes(tiff)


def make_jpeg(
    width: int = 256,
    height: int = 192,
    *,
    sof_marker: int = 0xC0,
    precision: int = 8,
    channels: int = 3,
    exif_tiff: bytes | None = None,
    include_sos: bool = True,
    include_eoi: bool = True,
    scan_payload: bytes = b"\x00\x11\x22\x33",
) -> bytes:
    """Build a minimal spec-compliant JPEG binary with optional APP1 EXIF."""
    parts = [b"\xff\xd8"]
    if exif_tiff is not None:
        app1_payload = b"Exif\x00\x00" + exif_tiff
        parts.append(b"\xff\xe1" + struct.pack(">H", len(app1_payload) + 2) + app1_payload)

    sof_body = struct.pack(">BHHB", precision, height, width, channels) + (
        b"\x01\x11\x00" * channels
    )
    parts.append(bytes([0xFF, sof_marker]) + struct.pack(">H", len(sof_body) + 2) + sof_body)

    if include_sos:
        sos_body = struct.pack(">B", channels) + (b"\x01\x00" * channels) + b"\x00\x3f\x00"
        parts.append(b"\xff\xda" + struct.pack(">H", len(sos_body) + 2) + sos_body)
        parts.append(scan_payload)
    if include_eoi:
        parts.append(b"\xff\xd9")
    return b"".join(parts)


def make_webp_vp8(width: int = 320, height: int = 240, *, truncate_bytes: int = 0) -> bytes:
    """Build a minimal WebP VP8 (lossy) binary."""
    frame_tag = b"\x10\x00\x00"
    start_code = b"\x9d\x01\x2a"
    dims = struct.pack("<HH", width & 0x3FFF, height & 0x3FFF)
    vp8_payload = frame_tag + start_code + dims + b"\x00\x00\x00\x00"
    chunk = b"VP8 " + struct.pack("<I", len(vp8_payload)) + vp8_payload
    riff_size = 4 + len(chunk)
    blob = b"RIFF" + struct.pack("<I", riff_size) + b"WEBP" + chunk
    return blob[:-truncate_bytes] if truncate_bytes > 0 else blob


def make_webp_vp8l(width: int = 120, height: int = 80, *, alpha: bool = True) -> bytes:
    """Build a minimal WebP VP8L (lossless) binary."""
    bits = ((width - 1) & 0x3FFF) | (((height - 1) & 0x3FFF) << 14) | ((1 if alpha else 0) << 28)
    payload = b"\x2f" + struct.pack("<I", bits) + b"\x00\x00\x00"
    chunk = b"VP8L" + struct.pack("<I", len(payload)) + payload
    return b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WEBP" + chunk


def make_webp_vp8x(
    width: int = 640,
    height: int = 480,
    *,
    alpha: bool = True,
    exif_tiff: bytes | None = None,
) -> bytes:
    """Build a minimal WebP VP8X (extended) binary with optional EXIF chunk."""
    flags = (0x10 if alpha else 0x00) | (0x08 if exif_tiff is not None else 0x00)
    vp8x_payload = (
        bytes([flags, 0, 0, 0])
        + (width - 1).to_bytes(3, "little")
        + (height - 1).to_bytes(3, "little")
    )
    chunks = [b"VP8X" + struct.pack("<I", len(vp8x_payload)) + vp8x_payload]
    if exif_tiff is not None:
        pad = b"\x00" if (len(exif_tiff) & 1) else b""
        chunks.append(b"EXIF" + struct.pack("<I", len(exif_tiff)) + exif_tiff + pad)
    body = b"".join(chunks)
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WEBP" + body


def make_gif(
    width: int = 100,
    height: int = 100,
    *,
    version: bytes = b"GIF89a",
    include_trailer: bool = True,
) -> bytes:
    """Build a minimal GIF87a/GIF89a binary."""
    lsd = struct.pack("<HHBBB", width, height, 0x70, 0, 0)
    return version + lsd + (b"\x3b" if include_trailer else b"")


def make_bmp(
    width: int = 64,
    height: int = 48,
    *,
    bpp: int = 24,
    core_header: bool = False,
    top_down: bool = False,
    truncate_bytes: int = 0,
) -> bytes:
    """Build a minimal BMP binary with BITMAPINFOHEADER or BITMAPCOREHEADER."""
    if core_header:
        dib = struct.pack("<IHHHH", 12, width, height, 1, bpp)
    else:
        raw_h = -height if top_down else height
        dib = struct.pack("<IiiHHIIiiII", 40, width, raw_h, 1, bpp, 0, 0, 2835, 2835, 0, 0)
    pixel_offset = 14 + len(dib)
    pixel_data = b"\x00" * 16
    declared_size = pixel_offset + len(pixel_data)
    file_hdr = b"BM" + struct.pack("<IHHI", declared_size, 0, 0, pixel_offset)
    blob = file_hdr + dib + pixel_data
    return blob[:-truncate_bytes] if truncate_bytes > 0 else blob
