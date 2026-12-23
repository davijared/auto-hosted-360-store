import ftplib
from pathlib import Path
from typing import Callable


def _ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str) -> None:
    parts = [p for p in remote_dir.replace("\\", "/").split("/") if p]
    ftp.cwd("/")
    cur = ""
    for part in parts:
        cur = f"{cur}/{part}"
        entered = False
        for candidate in (part, cur):
            try:
                ftp.cwd(candidate)
                entered = True
                break
            except ftplib.error_perm:
                pass
        if not entered:
            for target in (part, cur):
                try:
                    ftp.mkd(target)
                    break
                except ftplib.error_perm:
                    pass
            for candidate in (cur, part):
                try:
                    ftp.cwd(candidate)
                    break
                except ftplib.error_perm:
                    pass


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
        ftp.login((user or "xbox").strip() or "xbox", password)
        ftp.set_pasv(True)

        for file_path in files:
            rel = file_path.relative_to(local_dir)
            rel_parent = "" if str(rel.parent) in (".", "") else rel.parent.as_posix().strip("/")
            target_parent = f"{remote_dir.rstrip('/')}/{rel_parent}".rstrip("/")
            _ensure_remote_dir(ftp, target_parent)

            def _cb(chunk: bytes) -> None:
                nonlocal sent_bytes
                sent_bytes += len(chunk)
                if on_progress:
                    on_progress(rel.as_posix(), sent_bytes, total_bytes)

            with file_path.open("rb") as f:
                ftp.storbinary(f"STOR {file_path.name}", f, blocksize=65536, callback=_cb)

    return len(files)