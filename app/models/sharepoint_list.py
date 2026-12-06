"""Leitura do .txt com os nomes dos arquivos do SharePoint."""
from __future__ import annotations

from .errors import ReportError
from .nf import nf_from_filename


def read_txt_nfs(path: str) -> set[str]:
    """Retorna o conjunto de NFs (sem zeros à esquerda) presentes no .txt."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        raise ReportError(f"Não consegui abrir o .txt: {e}") from e
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeError:
            continue
    else:  # pragma: no cover - cp1252 raramente falha
        raise ReportError("Não consegui ler o .txt (codificação desconhecida).")
    nfs = {nf_from_filename(line) for line in text.splitlines() if line.strip()}
    nfs.discard("")
    return nfs
