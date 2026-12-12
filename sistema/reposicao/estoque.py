"""Estoque necessário e quantidade a pedir (M02, seções 2 e 4)."""
from __future__ import annotations

import math

from scipy.stats import norm


def estoque_necessario_normal(d_media: float, d_desvio: float, prazo_medio: float, prazo_desvio: float,
                              ciclo: float, nivel_servico: float) -> dict:
    """S = d̄·(L̄+R) + z·√((L̄+R)·σd² + d̄²·σL²)   — equações (3) a (5) do capítulo.

    d̄, σd: demanda média e desvio por dia útil (un/dia)
    L̄, σL: prazo médio e desvio (dias úteis); R: ciclo coberto (dias úteis)
    z: quantil da normal padrão para o nível de serviço
    """
    cobertura = prazo_medio + ciclo
    media = d_media * cobertura
    desvio = math.sqrt(cobertura * d_desvio ** 2 + d_media ** 2 * prazo_desvio ** 2)
    z = float(norm.ppf(nivel_servico))
    return {"dias_cobertura": cobertura, "demanda_media_cobertura": media, "desvio_cobertura": desvio,
            "z": z, "estoque_seguranca": z * desvio, "estoque_necessario": media + z * desvio}


def quantidade_pedido(necessidade: float, lote_minimo: float, multiplo: float) -> int:
    """Arredonda para cima ao múltiplo, respeitando o lote mínimo (M02, seção 4, p. 3)."""
    if necessidade <= 0:
        return 0
    q = max(necessidade, lote_minimo)
    return int(math.ceil(round(q / multiplo, 9)) * multiplo)
