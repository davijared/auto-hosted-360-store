import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .config import get_settings, load_ftp_config
from .ftp_client import upload_directory
from .pipeline import build_iso_from_library, ingest_inbox
from .scanner import scan_inbox

app = FastAPI(title="X360 Library Manager")
settings = get_settings()

TRANSFER_STATE = {"active": False, "file": "", "sent": 0, "total": 0, "percent": 0.0, "error": None}


class FtpConfigIn(BaseModel):
    host: str
    port: int = 21
    user: str = "xbox"
    password: str = ""
    remote_root: str = "/Hdd1/Games"


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """
    <!doctype html>
    <html lang="pt-BR">
    <head><meta charset="utf-8"><title>X360 Manager</title></head>
    <body style="font-family:sans-serif;max-width:860px;margin:2rem auto;">
      <h1>X360 Manager</h1>
      <button onclick="api('/api/scan','POST')">Escanear e Processar Inbox</button>
      <button onclick="refresh()">Atualizar</button>
      <pre id="status"></pre>
      <h2>Biblioteca</h2>
      <ul id="lib"></ul>
      <script>
        async function api(url, method='GET') {
          const r = await fetch(url, {method});
          document.getElementById('status').textContent = JSON.stringify(await r.json(), null, 2);
          setInterval(async()=>{const r=await fetch("/api/ftp/progress");if(r.ok){document.getElementById("status").textContent=JSON.stringify(await r.json(),null,2);}},3000);refresh();
        }
        async function refresh() {
          const lib = await (await fetch('/api/library')).json();
          document.getElementById('lib').innerHTML = lib.map(g =>
            `<li><b>${g.name}</b> —
             <button onclick="api('/api/library/${encodeURIComponent(g.name)}/iso','POST')">Gerar ISO</button>
             <button onclick="api('/api/library/${encodeURIComponent(g.name)}/ftp','POST')">Enviar FTP</button></li>`
          ).join('');
        }
        refresh();
      </script>
    </body></html>
    """


@app.get("/api/inbox")
def get_inbox():
    return [p.name for p in scan_inbox(settings.inbox_dir)]


@app.post("/api/scan")
def run_scan():
    return ingest_inbox(settings.settings if hasattr(settings, "settings") else settings)


@app.get("/api/library")
def list_library():
    settings.ensure_dirs()
    items = []
    for d in sorted(settings.library_dir.iterdir()):
        if not d.is_dir():
            continue
        has_iso = (d / "iso").exists() or any(f.suffix.lower() == ".iso" for f in d.rglob("*") if f.is_file())
        has_xex = (d / "xex").exists() or any(f.name.lower() == "default.xex" for f in d.rglob("*") if f.is_file())
        items.append({"name": d.name, "has_iso": has_iso, "has_xex": has_xex})
    return items


@app.post("/api/library/{folder_name}/iso")
def make_iso(folder_name: str):
    try:
        out = build_iso_from_library(settings, folder_name)
        return {"iso": str(out)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/ftp/config")
def get_ftp():
    return load_ftp_config(settings.ftp_config_path)


@app.post("/api/ftp/config")
def save_ftp(cfg: FtpConfigIn):
    settings.ftp_config_path.write_text(json.dumps(cfg.model_dump(), indent=2), encoding="utf-8")
    return {"saved": True}


@app.get("/api/ftp/progress")
def ftp_progress():
    return TRANSFER_STATE


@app.post("/api/library/{folder_name}/ftp")
def send_ftp(folder_name: str):
    folder = settings.library_dir / folder_name
    xex_dir = folder / "xex"
    if not xex_dir.exists():
        if folder.exists() and any(f.name.lower() == "default.xex" for f in folder.rglob("*") if f.is_file()):
            xex_dir = folder
        else:
            raise HTTPException(status_code=404, detail="Pasta xex não encontrada")
    cfg = load_ftp_config(settings.ftp_config_path)
    if not cfg.get("host"):
        raise HTTPException(status_code=400, detail="Configure o FTP em /api/ftp/config")

    TRANSFER_STATE.update({"active": True, "sent": 0, "total": 0, "percent": 0.0, "error": None})

    def _progress(rel: str, sent: int, total: int):
        TRANSFER_STATE.update({
            "file": rel,
            "sent": sent,
            "total": total,
            "percent": round((sent / total) * 100, 2) if total else 0.0,
        })

    try:
        remote_dir = f"{cfg['remote_root'].rstrip('/')}/{folder_name}"
        count = upload_directory(
            cfg["host"], int(cfg["port"]), cfg["user"], cfg["password"], xex_dir, remote_dir, _progress
        )
        TRANSFER_STATE["active"] = False
        return {"uploaded_files": count, "remote_dir": remote_dir}
    except Exception as exc:
        TRANSFER_STATE.update({"active": False, "error": str(exc)})
        raise HTTPException(status_code=500, detail=str(exc))