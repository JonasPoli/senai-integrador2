"""Simulação de Monte Carlo do ciclo do pedido.

Cada repetição percorre os dias a partir de T (dia 0):
  - estoque inicial = saldo físico (último dia antes de T);
  - pedidos em aberto chegam após um prazo sorteado entre os prazos
    observados que ainda são compatíveis com a idade do pedido; se houver
    atraso anunciado, a chegada não ocorre antes da data anunciada;
  - o pedido de T (quantidade Q) chega após um prazo sorteado (+ atraso);
  - o ciclo termina quando chega o pedido da revisão seguinte
    (T + horizonte + novo prazo sorteado, + atraso) (M02, seções 1 e 2);
  - a demanda de cada dia útil é sorteada da distribuição escolhida;
  - venda não atendida é perdida (M01, seção 1, p. 2).
Ruptura no ciclo = algum dia com demanda não atendida antes do fim do ciclo.
Os sorteios são feitos uma vez e reutilizados para todo Q (números
aleatórios comuns): assim o risco é monótono em Q e a busca é estável.
"""
from __future__ import annotations

import datetime as dt
import math

import numpy as np


class SimuladorCiclo:
    def __init__(self, *, T: dt.date, calendario, saldo: float, abertos: list[dict], prazos_corridos: np.ndarray,
                 atraso: int, horizonte: int, demanda: dict, n: int, semente: int):
        self.rng = np.random.default_rng(semente)
        self.n = n
        L = np.asarray(prazos_corridos, dtype=int)
        if len(L) == 0:
            raise ValueError("sem prazos observados")
        rng = self.rng
        self.off_novo = rng.choice(L, n) + atraso
        self.fim = horizonte + rng.choice(L, n) + atraso
        off_abertos = []
        for a in abertos:
            idade = int(a["dias_em_aberto"])
            cand = L[L + atraso >= idade]
            if len(cand):
                off = rng.choice(cand, n) + atraso - idade
            else:  # mais atrasado que qualquer prazo observado: chegada incerta nas próximas semanas
                off = rng.integers(0, max(2, int(np.std(L)) * 2 + 1), n)
            if a.get("chegada_minima_offset") is not None:
                off = np.maximum(off, int(a["chegada_minima_offset"]))
            off_abertos.append((float(a["a_receber"]), np.maximum(off, 0)))
        limites = [int(self.fim.max()), int(self.off_novo.max())] + [int(o.max()) + 1 for _, o in off_abertos]
        self.H = max(limites) + 1
        self.mask = calendario.mascara(T, self.H)
        self.dds = calendario.dias_semana(T, self.H)
        self.D = self._sortear_demanda(demanda)
        self.base_chegadas = np.zeros((n, self.H))
        idx = np.arange(n)
        for qtd, off in off_abertos:
            np.add.at(self.base_chegadas, (idx, np.minimum(off, self.H - 1)), qtd)
        self.saldo = float(saldo)
        self.demanda_info = demanda

    def _sortear_demanda(self, d: dict) -> np.ndarray:
        rng, n, H = self.rng, self.n, self.H
        mu = float(d["media"])
        fat = d.get("fatores_dia_semana") or {}
        media_t = np.array([mu * fat.get(int(w), 1.0) for w in self.dds]) * self.mask
        fam = d["familia"]
        if mu <= 0:
            return np.zeros((n, H))
        if fam == "normal":
            sd_t = float(d["desvio"]) * media_t / mu
            D = media_t + sd_t * rng.standard_normal((n, H))
        elif fam == "empirica":
            vals = np.asarray(d["valores"], dtype=float)
            vals = vals / vals.mean() if vals.mean() > 0 else vals
            D = rng.choice(vals, (n, H)) * media_t
        elif fam == "poisson":
            D = rng.poisson(np.broadcast_to(media_t, (n, H))).astype(float)
        elif fam == "binomial_negativa":
            k = float(d["n_bn"])
            p = np.where(media_t > 0, k / (k + media_t), 1.0)
            D = rng.negative_binomial(k, np.broadcast_to(p, (n, H))).astype(float)
        else:
            raise ValueError(fam)
        return np.maximum(D, 0.0) * self.mask

    def avaliar(self, Q: float) -> dict:
        n, H = self.n, self.H
        chegadas = self.base_chegadas.copy()
        if Q > 0:
            chegadas[np.arange(n), np.minimum(self.off_novo, H - 1)] += Q
        inv = np.full(n, self.saldo)
        perdido = np.zeros(n)
        rompeu = np.zeros(n, dtype=bool)
        rompeu_antes = np.zeros(n, dtype=bool)
        rompeu_depois = np.zeros(n, dtype=bool)
        soma_inv = np.zeros(n)
        demanda_ciclo = np.zeros(n)
        for t in range(H):
            ativo = t < self.fim
            inv += chegadas[:, t]
            d = self.D[:, t] * ativo
            falta = np.maximum(d - inv, 0.0)
            perdido += falta
            rompeu |= falta > 1e-9
            rompeu_antes |= (falta > 1e-9) & (t < self.off_novo)
            rompeu_depois |= (falta > 1e-9) & (t >= self.off_novo)
            inv = np.maximum(inv - d, 0.0)
            soma_inv += inv * ativo
            demanda_ciclo += d
        dias = np.maximum(self.fim, 1)
        return {
            "Q": float(Q),
            "risco_ruptura": float(rompeu.mean()),
            "risco_antes_chegada_pedido": float(rompeu_antes.mean()),
            "risco_apos_chegada_pedido": float(rompeu_depois.mean()),
            "unidades_perdidas_media": float(perdido.mean()),
            "nivel_atendimento_unidades": float(1 - perdido.sum() / max(demanda_ciclo.sum(), 1e-9)),
            "estoque_medio": float((soma_inv / dias).mean()),
            "dias_ciclo_medio": float(self.fim.mean()),
            "n_simulacoes": n,
        }

    def buscar_quantidade(self, alvo_risco: float, lote: float, multiplo: float, demanda_media: float) -> dict:
        """Menor Q (com lote e múltiplo) cujo risco simulado no ciclo é <= alvo.

        Se nem um Q muito grande atinge o alvo, a ruptura acontece antes da
        chegada do pedido e não depende de Q. Nesse caso a meta é declarada
        inatingível e a busca passa a usar o risco APÓS a chegada do pedido
        (o período que o pedido de T de fato protege).
        """
        k_min = max(1, math.ceil(lote / multiplo))
        k_max = max(k_min, math.ceil(demanda_media * (self.H + 5) * 3 / multiplo) + k_min)
        grande = self.avaliar(k_max * multiplo)
        piso = grande["risco_ruptura"]
        atingivel = piso <= alvo_risco
        criterio = "risco_ruptura" if atingivel else "risco_apos_chegada_pedido"
        r0 = self.avaliar(0)
        if r0[criterio] <= alvo_risco:
            return {"Q": 0, "risco": r0, "meta_atingivel": atingivel, "piso_risco": float(piso), "criterio": criterio}
        lo, hi = k_min, k_max
        if self.avaliar(hi * multiplo)[criterio] > alvo_risco:
            return {"Q": int(hi * multiplo), "risco": grande, "meta_atingivel": False, "piso_risco": float(piso),
                    "criterio": criterio}
        while lo < hi:
            mid = (lo + hi) // 2
            if self.avaliar(mid * multiplo)[criterio] <= alvo_risco:
                hi = mid
            else:
                lo = mid + 1
        Q = hi * multiplo
        return {"Q": int(Q), "risco": self.avaliar(Q), "meta_atingivel": atingivel, "piso_risco": float(piso),
                "criterio": criterio}
