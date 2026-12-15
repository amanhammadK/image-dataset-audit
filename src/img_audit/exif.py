"""Pure-Python TIFF/EXIF and GPS IFD binary metadata parser."""

from __future__ import annotations

import struct
from typing import Any

from img_audit.models import ExifInfo

# TIFF type sizes in bytes
_TYPE_SIZES: dict[int, int] = {
    1: 1,  # BYTE
    2: 1,  # ASCII
    3: 2,  # SHORT
    4: 4,  # LONG
    5: 8,  # RATIONAL
    6: 1,  # SBYTE
    7: 1,  # UNDEFINED
    8: 2,  # SSHORT
    9: 4,  # SLONG
    10: 8,  # SRATIONAL
    11: 4,  # FLOAT
    12: 8,  # DOUBLE
}

_TAG_MAKE = 0x010F
_TAG_MODEL = 0x0110
_TAG_ORIENTATION = 0x0112
_TAG_SOFTWARE = 0x0131
_TAG_DATETIME = 0x0132
_TAG_EXIF_IFD = 0x8769
_TAG_GPS_IFD = 0x8825
_TAG_DATETIME_ORIGINAL = 0x9003

_GPS_TAG_NAMES: dict[int, str] = {
    0x0000: "GPSVersionID",
    0x0001: "GPSLatitudeRef",
    0x0002: "GPSLatitude",
    0x0003: "GPSLongitudeRef",
    0x0004: "GPSLongitude",
    0x0005: "GPSAltitudeRef",
    0x0006: "GPSAltitude",
    0x0007: "GPSTimeStamp",
    0x0008: "GPSSatellites",
    0x0009: "GPSStatus",
    0x000A: "GPSMeasureMode",
    0x000B: "GPSDOP",
    0x000C: "GPSSpeedRef",
    0x000D: "GPSSpeed",
    0x000E: "GPSTrackRef",
    0x000F: "GPSTrack",
    0x0010: "GPSImgDirectionRef",
    0x0011: "GPSImgDirection",
    0x0012: "GPSMapDatum",
    0x001D: "GPSDateStamp",
}

_MAX_IFD_ENTRIES = 512


def _read_value_bytes(
    tiff: bytes,
    entry_offset: int,
    field_type: int,
    count: int,
    endian: str,
) -> bytes | None:
    """Return raw bytes for one TIFF IFD entry, or None if out of bounds."""
    unit_size = _TYPE_SIZES.get(field_type)
    if unit_size is None or count <= 0 or count > 65536:
        return None
    total_size = unit_size * count
    if total_size <= 4:
        return tiff[entry_offset + 8 : entry_offset + 8 + total_size]
    value_offset = struct.unpack_from(f"{endian}I", tiff, entry_offset + 8)[0]
    if value_offset < 8 or value_offset + total_size > len(tiff):
        return None
    return tiff[value_offset : value_offset + total_size]


def _decode_ascii(raw: bytes | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
    return cleaned or None


def _decode_uint(raw: bytes | None, field_type: int, endian: str) -> int | None:
    if not raw:
        return None
    if field_type == 3 and len(raw) >= 2:
        return int(struct.unpack_from(f"{endian}H", raw, 0)[0])
    if field_type == 4 and len(raw) >= 4:
        return int(struct.unpack_from(f"{endian}I", raw, 0)[0])
    if field_type == 1 and len(raw) >= 1:
        return int(raw[0])
    return None


def _decode_rationals(raw: bytes | None, count: int, endian: str) -> list[float] | None:
    if not raw or len(raw) < count * 8:
        return None
    values: list[float] = []
    for idx in range(count):
        num, den = struct.unpack_from(f"{endian}II", raw, idx * 8)
        if den == 0:
            return None
        values.append(num / den)
    return values


def _read_ifd(
    tiff: bytes,
    offset: int,
    endian: str,
    visited: set[int],
) -> dict[int, tuple[int, int, bytes | None]]:
    """Read a single TIFF IFD table safely with cycle and bounds protection."""
    entries: dict[int, tuple[int, int, bytes | None]] = {}
    if offset in visited or offset < 8 or offset + 2 > len(tiff):
        return entries
    visited.add(offset)

    num_entries = struct.unpack_from(f"{endian}H", tiff, offset)[0]
    if num_entries > _MAX_IFD_ENTRIES:
        num_entries = _MAX_IFD_ENTRIES

    base = offset + 2
    for idx in range(num_entries):
        entry_off = base + idx * 12
        if entry_off + 12 > len(tiff):
            break
        tag, field_type, count = struct.unpack_from(f"{endian}HHI", tiff, entry_off)
        raw = _read_value_bytes(tiff, entry_off, field_type, count, endian)
        entries[tag] = (field_type, count, raw)
    return entries


def _dms_to_decimal(dms: list[float] | None, ref: str | None) -> float | None:
    if not dms or len(dms) != 3:
        return None
    deg, minutes, seconds = dms
    decimal = deg + (minutes / 60.0) + (seconds / 3600.0)
    if ref and ref.upper() in ("S", "W"):
        decimal = -abs(decimal)
    return round(decimal, 6)


def parse_exif_tiff(payload: bytes) -> ExifInfo:
    """Parse EXIF/TIFF binary payload and detect GPS IFD privacy leaks.

    Accepts either a JPEG APP1 payload prefixed with ``Exif\\x00\\x00`` or a raw
    TIFF structure starting with ``II`` or ``MM`` (as found in PNG eXIf and WebP EXIF).
    """
    info = ExifInfo()
    if not payload:
        return info

    tiff = payload[6:] if payload.startswith(b"Exif\x00\x00") else payload
    if len(tiff) < 8:
        return info

    bom = tiff[:2]
    if bom == b"II":
        endian = "<"
        byte_order = "little"
    elif bom == b"MM":
        endian = ">"
        byte_order = "big"
    else:
        return info

    magic, ifd0_offset = struct.unpack_from(f"{endian}HI", tiff, 2)
    if magic != 42:
        return info

    info.present = True
    info.byte_order = byte_order

    visited: set[int] = set()
    ifd0 = _read_ifd(tiff, ifd0_offset, endian, visited)
    info.tag_count = len(ifd0)

    if _TAG_MAKE in ifd0:
        info.make = _decode_ascii(ifd0[_TAG_MAKE][2])
    if _TAG_MODEL in ifd0:
        info.model = _decode_ascii(ifd0[_TAG_MODEL][2])
    if _TAG_SOFTWARE in ifd0:
        info.software = _decode_ascii(ifd0[_TAG_SOFTWARE][2])
    if _TAG_DATETIME in ifd0:
        info.datetime = _decode_ascii(ifd0[_TAG_DATETIME][2])
    if _TAG_ORIENTATION in ifd0:
        ft, _, raw = ifd0[_TAG_ORIENTATION]
        info.orientation = _decode_uint(raw, ft, endian)

    # Optional ExifIFD for DateTimeOriginal and tag count
    if _TAG_EXIF_IFD in ifd0:
        ft, _, raw = ifd0[_TAG_EXIF_IFD]
        exif_offset = _decode_uint(raw, ft, endian)
        if exif_offset is not None:
            exif_ifd = _read_ifd(tiff, exif_offset, endian, visited)
            info.tag_count += len(exif_ifd)
            if info.datetime is None and _TAG_DATETIME_ORIGINAL in exif_ifd:
                info.datetime = _decode_ascii(exif_ifd[_TAG_DATETIME_ORIGINAL][2])

    # GPSInfo IFD pointer (0x8825)
    if _TAG_GPS_IFD in ifd0:
        ft, _, raw = ifd0[_TAG_GPS_IFD]
        gps_offset = _decode_uint(raw, ft, endian)
        info.has_gps = True
        if gps_offset is not None:
            gps_ifd = _read_ifd(tiff, gps_offset, endian, visited)
            info.tag_count += len(gps_ifd)
            info.gps_tags = [_GPS_TAG_NAMES.get(tag, f"0x{tag:04X}") for tag in sorted(gps_ifd)]

            lat_ref = _decode_ascii(gps_ifd[0x0001][2]) if 0x0001 in gps_ifd else None
            lon_ref = _decode_ascii(gps_ifd[0x0003][2]) if 0x0003 in gps_ifd else None

            lat_dms: list[float] | None = None
            if 0x0002 in gps_ifd:
                lat_ft, lat_cnt, lat_raw = gps_ifd[0x0002]
                if lat_ft == 5 and lat_cnt == 3:
                    lat_dms = _decode_rationals(lat_raw, 3, endian)

            lon_dms: list[float] | None = None
            if 0x0004 in gps_ifd:
                lon_ft, lon_cnt, lon_raw = gps_ifd[0x0004]
                if lon_ft == 5 and lon_cnt == 3:
                    lon_dms = _decode_rationals(lon_raw, 3, endian)

            info.gps_latitude = _dms_to_decimal(lat_dms, lat_ref)
            info.gps_longitude = _dms_to_decimal(lon_dms, lon_ref)

    return info


def merge_exif(primary: ExifInfo, candidate: ExifInfo) -> ExifInfo:
    """Merge a newly parsed ExifInfo into an existing one, preserving GPS findings."""
    if not candidate.present:
        return primary
    if not primary.present:
        return candidate
    if candidate.has_gps and not primary.has_gps:
        primary.has_gps = True
        primary.gps_latitude = candidate.gps_latitude
        primary.gps_longitude = candidate.gps_longitude
        primary.gps_tags = list(candidate.gps_tags)
    for attr in ("make", "model", "software", "datetime", "orientation"):
        if getattr(primary, attr) is None:
            val: Any = getattr(candidate, attr)
            if val is not None:
                setattr(primary, attr, val)
    primary.tag_count = max(primary.tag_count, candidate.tag_count)
    return primary
