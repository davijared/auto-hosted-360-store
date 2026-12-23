import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    data_dir: Path
    extract_xiso_bin: str

    @property
    def inbox_dir(self) -> Path:
        return self.data_dir / "inbox"

    @property
    def library_dir(self) -> Path:
        return self.data_dir / "library"

    @property
    def config_dir(self) -> Path:
        return self.data_dir / "config"

    @property
    def ftp_config_path(self) -> Path:
        return self.config_dir / "ftp.json"

    def ensure_dirs(self) -> None:
        for d in (self.inbox_dir, self.library_dir, self.config_dir):
            d.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    base = Path(os.getenv("X360_DATA_DIR", ".")).resolve()
    xiso = os.getenv("EXTRACT_XISO_BIN", "extract-xiso")
    settings = Settings(data_dir=base, extract_xiso_bin=xiso)
    settings.ensure_dirs()
    return settings


def load_ftp_config(path: Path) -> dict:
    if not path.exists():
        return {"host": "", "port": 21, "user": "xbox", "password": "", "remote_root": "/Hdd1/Games"}
    return json.loads(path.read_text(encoding="utf-8"))