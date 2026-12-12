"""Calendário de funcionamento: segunda a sábado, exceto feriados (M03, seção 7, p. 3)."""
from __future__ import annotations

import datetime as dt
from functools import lru_cache

import numpy as np
import pandas as pd


class Calendario:
    def __init__(self, feriados: set[dt.date]):
        self.feriados = set(feriados)

    def dia_util(self, d: dt.date) -> bool:
        return d.weekday() < 6 and d not in self.feriados

    def dias_uteis_entre(self, inicio: dt.date, fim: dt.date) -> int:
        """Dias úteis em (inicio, fim]: usado para converter prazo corrido em útil."""
        if fim <= inicio:
            return 0
        return sum(self.dia_util(inicio + dt.timedelta(days=k)) for k in range(1, (fim - inicio).days + 1))

    def mascara(self, inicio: dt.date, n_dias: int) -> np.ndarray:
        """Vetor booleano: o dia inicio+k é dia útil?"""
        return np.array([self.dia_util(inicio + dt.timedelta(days=k)) for k in range(n_dias)], dtype=bool)

    def dias_semana(self, inicio: dt.date, n_dias: int) -> np.ndarray:
        return np.array([(inicio + dt.timedelta(days=k)).weekday() for k in range(n_dias)], dtype=int)

    def uteis_no_periodo(self, inicio: dt.date, fim_exclusivo: dt.date) -> list[dt.date]:
        n = (fim_exclusivo - inicio).days
        return [inicio + dt.timedelta(days=k) for k in range(max(n, 0)) if self.dia_util(inicio + dt.timedelta(days=k))]


def para_data(x) -> dt.date:
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    return pd.Timestamp(x).date()
