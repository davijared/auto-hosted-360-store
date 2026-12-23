import struct
from pathlib import Path

XEX2_MAGIC = b"XEX2"
OPT_HEADER_TITLE_ID = 0x00040006


def extract_title_id_from_xex(xex_path: Path) -> str | None:
    data = xex_path.read_bytes()
    if len(data) < 24 or data[:4] != XEX2_MAGIC:
        return None

    module_flags, pe_data_offset, reserved, security_info_offset, opt_header_count = struct.unpack_from(
        ">IIIII", data, 4
    )
    offset = 24
    for _ in range(opt_header_count):
        if offset + 8 > len(data):
            break
        key, value = struct.unpack_from(">II", data, offset)
        offset += 8
        if key == OPT_HEADER_TITLE_ID:
            return f"{value:08X}"
    return None


def find_default_xex(root: Path) -> Path | None:
    for candidate in ("default.xex", "DEFAULT.XEX"):
        p = root / candidate
        if p.is_file():
            return p
    for p in root.rglob("*.xex"):
        if p.name.lower() == "default.xex":
            return p
    return None