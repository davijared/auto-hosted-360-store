import ftplib
from pathlib import Path
from typing import Callable


def _ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str) -> None:
    parts = [p for p in remote_dir.replace("\\", "/").split("/") if p]
    ftp.cwd("/")
    for part in parts:
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part)
            ftp.cwd(part)


def upload_directory(
    host: str,
    port: int,
    user: str,
    password: str,
    local_dir: Path,
    remote_dir: str,
    on_progress: Callable[[str, int, int], None] | None = None,
) -> int:
    files = [p for p in local_dir.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    sent_bytes = 0

    with ftplib.FTP() as ftp:
        ftp.connect(host, port, timeout=30)
        ftp.login(user, password)
        ftp.set_pasv(True)

        for file_path in files:
            rel = file_path.relative_to(local_dir)
            target_parent = f"{remote_dir.rstrip('/')}/{rel.parent.as_posix()}".rstrip("/")
            _ensure_remote_dir(ftp, target_parent)

            def _cb(chunk: bytes) -> None:
                nonlocal sent_bytes
                sent_bytes += len(chunk)
                if on_progress:
                    on_progress(rel.as_posix(), sent_bytes, total_bytes)

            with file_path.open("rb") as f:
                ftp.storbinary(f"STOR {file_path.name}", f, blocksize=65536, callback=_cb)

    return len(files)