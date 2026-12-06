"""Leitura do .txt com os nomes dos arquivos do SharePoint."""
from __future__ import annotations

import os

from .errors import ReportError
from .nf import nf_from_filename


SCAN_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}  # formatos de NF digitalizada


def read_folder_nfs(path: str, recursive: bool = True) -> set[str]:
    """Lê os nomes dos arquivos de uma pasta (SharePoint sincronizado ou unidade de rede).

    Equivale ao .txt gerado por PowerShell, mas direto da pasta. Só considera arquivos digitalizados
    (PDF/imagem), para que outros arquivos soltos na pasta não virem "NFs".
    """
    if not os.path.isdir(path):
        raise ReportError(f"A pasta não foi encontrada ou está inacessível:\n{path}")
    nfs: set[str] = set()
    for _root, _dirs, files in os.walk(path, onerror=lambda e: None):  # pula subpastas sem permissão
        for name in files:
            if name.startswith("~$") or os.path.splitext(name)[1].lower() not in SCAN_EXTENSIONS:
                continue
            nf = nf_from_filename(name)
            if nf:
                nfs.add(nf)
        if not recursive:
            break
    return nfs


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
