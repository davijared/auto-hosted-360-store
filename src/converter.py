import shutil
import subprocess
from pathlib import Path


class ConversionError(RuntimeError):
    pass


def _run_xiso(bin_path: str, args: list[str], cwd: Path | None = None) -> None:
    cmd = [bin_path, *args]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise ConversionError(f"extract-xiso falhou ({proc.returncode}): {proc.stderr or proc.stdout}")


def iso_to_xex(bin_path: str, iso_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _run_xiso(bin_path, ["-d", str(out_dir), "-x", str(iso_path)])


def xex_dir_to_iso(bin_path: str, xex_dir: Path, iso_out: Path) -> None:
    iso_out.parent.mkdir(parents=True, exist_ok=True)
    _run_xiso(bin_path, ["-c", str(xex_dir), str(iso_out)])


def god_to_iso_stub(god_file: Path, iso_out: Path) -> None:
    # Conversão completa de GOD (STFS/CON/LIVE) exige parser de blocos;
    # como fallback seguro no MVP, copia o pacote para revisão se não houver ferramenta externa.
    iso_out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(god_file, iso_out.with_suffix(".god"))
    raise ConversionError(
        "Leitura/conversão nativa de GOD ainda não implementada no MVP; arquivo copiado como .god para revisão."
    )