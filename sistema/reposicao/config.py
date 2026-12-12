"""Carrega config/parametros.toml e resolve caminhos relativos à pasta do sistema."""
from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CONFIG = RAIZ / "config" / "parametros.toml"


@lru_cache(maxsize=1)
def carregar_config(caminho: str | None = None) -> dict:
    arq = Path(caminho) if caminho else ARQUIVO_CONFIG
    with open(arq, "rb") as f:
        cfg = tomllib.load(f)
    for chave in ("pasta", "manuais", "cache"):
        cfg["dados"][chave] = str((RAIZ / cfg["dados"][chave]).resolve())
    return cfg
