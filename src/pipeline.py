import re
import shutil
import tempfile
from pathlib import Path

from .config import Settings
from .converter import ConversionError, god_to_iso_stub, iso_to_xex, xex_dir_to_iso
from .scanner import is_god_package, scan_inbox
from .xex_parser import extract_title_id_from_xex, find_default_xex


def slug_game_name(raw_name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "", raw_name).strip()
    return cleaned or "Jogo Desconhecido"


def ingest_inbox(settings: Settings) -> list[dict]:
    results = []
    for item in scan_inbox(settings.inbox_dir):
        suffix = item.suffix.lower()
        entry = {"file": item.name, "status": "ok"}

        try:
            if suffix == ".iso":
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_xex = Path(tmp) / "xex"
                    iso_to_xex(settings.extract_xiso_bin, item, tmp_xex)
                    default_xex = find_default_xex(tmp_xex)
                    title_id = extract_title_id_from_xex(default_xex) if default_xex else "00000000"
                    folder = settings.library_dir / f"{title_id} - {slug_game_name(item.stem)}"
                    iso_dest = folder / "iso" / item.name
                    xex_dest = folder / "xex"
                    iso_dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(item), iso_dest)
                    if xex_dest.exists():
                        shutil.rmtree(xex_dest)
                    shutil.copytree(tmp_xex, xex_dest)
                    entry.update({"title_id": title_id, "library_dir": str(folder)})

            elif suffix == ".xex":
                title_id = extract_title_id_from_xex(item) or "00000000"
                folder = settings.library_dir / f"{title_id} - {slug_game_name(item.stem)}"
                xex_dest = folder / "xex" / item.name
                xex_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(item), xex_dest)
                entry.update({"title_id": title_id, "library_dir": str(folder)})

            elif is_god_package(item):
                folder = settings.library_dir / f"00000000 - {slug_game_name(item.name)}"
                god_to_iso_stub(item, folder / "iso" / f"{item.name}.iso")

            else:
                entry["status"] = "ignored"
        except ConversionError as exc:
            entry["status"] = "error"
            entry["detail"] = str(exc)

        results.append(entry)
    return results


def build_iso_from_library(settings: Settings, folder_name: str) -> Path:
    folder = settings.library_dir / folder_name
    xex_dir = folder / "xex"
    if not xex_dir.exists():
        if any(f.name.lower() == "default.xex" for f in folder.rglob("*") if f.is_file()):
            xex_dir = folder
        else:
            raise FileNotFoundError(f"Pasta xex não encontrada em {folder}")
    iso_out = folder / "iso" / f"{folder_name}.iso"
    xex_dir_to_iso(settings.extract_xiso_bin, xex_dir, iso_out)
    return iso_out