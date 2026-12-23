from pathlib import Path


def scan_inbox(inbox_dir: Path) -> list[Path]:
    inbox_dir.mkdir(parents=True, exist_ok=True)
    items = [
        p for p in inbox_dir.iterdir()
        if p.is_file() and not p.name.startswith(".")
    ]
    return sorted(items, key=lambda p: p.name.lower())


def is_god_package(path: Path) -> bool:
    # Pacotes GOD costumam ter arquivos sem extensão de 16 hex chars (ex.: 4D5307E600000000)
    return path.is_file() and path.suffix == "" and len(path.name) == 16