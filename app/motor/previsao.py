"""Previsão de chegada de um veículo a um ponto.

Método:
1. Posição: último trecho de registros com o mesmo shape_id, projetado sobre o traçado (como o gabarito).
2. Tempo até o ponto: soma, trecho a trecho, do tempo típico entre pontos consecutivos calibrado no histórico
   (app/motor/calibracao.py). Trecho sem histórico: distância / velocidade típica do traçado.
3. Chegada = instante do último registro + tempo até o ponto (nunca antes de T).

Só usa registros disponíveis em T (app.motor.gps.disponiveis): regra de corte da SMTR.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.motor.geo import dist_m, projeta, xy
from app.motor.gps import Registro, disponiveis
from app.motor.gtfs import Gtfs

VEL_PADRAO = 5.0          # m/s (18 km/h), só quando não há histórico nenhum no traçado
IDADE_MAX = 300           # s: posição mais velha que isso não serve para prever
import os as _os
FATOR_PESO = float(_os.getenv("MOTOR_FATOR_PESO", "0"))   # testado em 0,5 e 1: piorou nos 5 exemplos. Desligado
JANELA_RITMO = float(_os.getenv("MOTOR_JANELA_RITMO", "600"))


@dataclass
class Posicao:
    shape_id: str
    dist: float           # metros ao longo do traçado
    t: float              # instante do registro usado
    afastamento: float    # metros até o traçado
    trilha: list | None = None   # [(t, dist)] dos registros no traçado, para medir o ritmo do veículo


class Previsor:
    def __init__(self, gtfs: Gtfs, calibracao: dict):
        self.gtfs = gtfs
        self.trechos: dict[str, float] = calibracao.get("trechos", {})
        self._vel_tracado: dict[str, float] = {}

    def posicao(self, disp: list[Registro]) -> Posicao | None:
        if not disp:
            return None
        s = disp[-1].shape_id
        shp = self.gtfs.tracados.get(s)
        if not s or shp is None:
            return None
        j = len(disp)
        while j > 0 and disp[j - 1].shape_id == s:
            j -= 1
        run = disp[j:][-40:]
        X, Y = xy([r.lat for r in run], [r.lon for r in run])
        prev, off, trilha = None, 999.0, []
        for q in range(len(run)):
            d, off = projeta(float(X[q]), float(Y[q]), shp, prev)
            if off <= 60:
                prev = d
                trilha.append((run[q].t, d))
        if prev is None:
            return None
        return Posicao(s, prev, run[-1].t, off, trilha)

    def vel_tracado(self, shape_id: str) -> float:
        if shape_id not in self._vel_tracado:
            pts = self.gtfs.pontos_do_tracado(shape_id)
            dist = tempo = 0.0
            for a, b in zip(pts, pts[1:]):
                t = self.trechos.get(f"{a[1]}|{b[1]}")
                if t:
                    dist += b[3] - a[3]
                    tempo += t
            self._vel_tracado[shape_id] = min(max(dist / tempo, 2.0), 15.0) if tempo > 0 else VEL_PADRAO
        return self._vel_tracado[shape_id]

    def tempo_trecho(self, shape_id: str, a, b) -> float:
        t = self.trechos.get(f"{a[1]}|{b[1]}")
        return t if t else (b[3] - a[3]) / self.vel_tracado(shape_id)

    def _acumulado(self, shape_id: str, pts, x: float) -> float:
        """Tempo típico (s) desde o primeiro ponto do traçado até a distância x."""
        if x <= pts[0][3]:
            return (x - pts[0][3]) / self.vel_tracado(shape_id)
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            seg = self.tempo_trecho(shape_id, a, b)
            if x <= b[3]:
                return acc + seg * (x - a[3]) / max(b[3] - a[3], 1)
            acc += seg
        return acc + (x - pts[-1][3]) / self.vel_tracado(shape_id)

    def fator_ritmo(self, pos: Posicao, pts) -> float:
        """Ritmo do veículo nos últimos minutos comparado ao típico (1 = normal, 1,3 = 30% mais lento)."""
        if not pos.trilha or FATOR_PESO == 0:
            return 1.0
        ini = next(((t, d) for t, d in pos.trilha if t >= pos.t - JANELA_RITMO), None)
        if ini is None or pos.dist - ini[1] < 300 or pos.t - ini[0] < 120:
            return 1.0
        tipico = self._acumulado(pos.shape_id, pts, pos.dist) - self._acumulado(pos.shape_id, pts, ini[1])
        if tipico <= 0:
            return 1.0
        f = min(max((pos.t - ini[0]) / tipico, 0.6), 1.8)
        return 1 + FATOR_PESO * (f - 1)

    def tempo_ate(self, pos: Posicao, stop_id: str) -> float | None:
        """Segundos da posição até o ponto, ou None se o ponto não está à frente no traçado."""
        pts = self.gtfs.pontos_do_tracado(pos.shape_id)
        alvo = next((p for p in pts if p[1] == stop_id and p[3] > pos.dist - 30), None)
        if alvo is None:
            return None
        tt = max(self._acumulado(pos.shape_id, pts, alvo[3]) - self._acumulado(pos.shape_id, pts, pos.dist), 0)
        return tt * self.fator_ritmo(pos, pts)

    def prever(self, regs: list[Registro], T: float, stop_id: str) -> float | None:
        """Instante previsto (epoch) da chegada ao ponto, usando só o que se sabia em T."""
        disp = disponiveis(regs, T)
        return self.prever_disp(disp, T, stop_id)

    def prever_disp(self, disp: list[Registro], T: float, stop_id: str, pos: Posicao | None = None) -> float | None:
        if not disp or T - disp[-1].t > IDADE_MAX:
            return None
        pos = pos or self.posicao(disp)
        if pos is not None:
            tt = self.tempo_ate(pos, stop_id)
            if tt is not None:
                return max(T, pos.t + tt)
        # sem traçado utilizável: linha reta × 1,3 na velocidade típica (como a linha de base)
        p = self.gtfs.pontos.get(stop_id)
        if p is None:
            return None
        r = disp[-1]
        return max(T, r.t + 1.3 * dist_m(r.lat, r.lon, p[1], p[2]) / VEL_PADRAO)
