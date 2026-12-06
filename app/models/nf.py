"""Normalização de números de NF / remessa."""
from __future__ import annotations

import re


def strip_zeros(value) -> str:
    """'000051411' -> '51411'. Vazio ou só zeros -> ''."""
    return re.sub(r"\D", "", str(value or "")).lstrip("0")


def nf_from_filename(line: str) -> str:
    """Extrai o número da NF do nome do arquivo ('51441.pdf', '51441-1.pdf', 'pasta/51441_2.PDF').

    Pega o primeiro bloco de dígitos do nome (a série, se houver, vem depois).
    """
    name = line.strip().strip('"').replace("\\", "/").rsplit("/", 1)[-1]
    m = re.search(r"\d+", name)
    return strip_zeros(m.group(0)) if m else ""
