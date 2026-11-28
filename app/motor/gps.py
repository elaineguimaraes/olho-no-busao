"""Leitura e limpeza do GPS da SMTR (arquivos JSONL por minuto).

Limpeza:
- sem coordenada ou sem datetime: descartado;
- relógio errado ou registro antigo reenviado (datetime fora de [minuto - 10 min, minuto + 2 min]): descartado;
- repetidos (mesmo veículo e datetime): fica um.

REGRA DE CORTE: `disponiveis(regs, T)` devolve só registros com datetime < T E minuto_utc < T.
Toda previsão ou verificação no instante T usa apenas essa função.
"""
from __future__ import annotations

import collections
import json
from typing import Iterable, NamedTuple

from app.motor.geo import abrir, ts


class Registro(NamedTuple):
    t: float          # datetime do registro (epoch)
    lat: float
    lon: float
    shape_id: str
    servico: str
    velocidade: float
    m: float          # minuto_utc em que o servidor recebeu (epoch)


def ler_gps(caminhos: Iterable[str], veiculos: set[str] | None = None) -> tuple[dict[str, list[Registro]], collections.Counter]:
    tr: dict[str, set] = collections.defaultdict(set)
    stats: collections.Counter = collections.Counter()
    for caminho in caminhos:
        with abrir(caminho) as f:
            for linha in f:
                try:
                    obj = json.loads(linha)
                except ValueError:
                    stats["linha_invalida"] += 1
                    continue
                m = ts(obj["minuto_utc"])
                for r in obj.get("registros", []):
                    vid = r.get("id_veiculo")
                    if veiculos is not None and vid not in veiculos:
                        continue
                    if r.get("latitude") is None or r.get("longitude") is None or not r.get("datetime"):
                        stats["sem_posicao"] += 1
                        continue
                    t = ts(r["datetime"])
                    if t < m - 600 or t > m + 120:
                        stats["relogio_errado"] += 1
                        continue
                    novo = Registro(t, r["latitude"], r["longitude"], r.get("shape_id") or "",
                                    r.get("servico") or "", float(r.get("velocidade") or 0), m)
                    if novo in tr[vid]:
                        stats["repetidos"] += 1
                    tr[vid].add(novo)
    out = {}
    for vid, regs in tr.items():
        ordenados = sorted(regs)
        unicos = [r for i, r in enumerate(ordenados) if i == 0 or r.t != ordenados[i - 1].t]
        stats["repetidos"] += len(ordenados) - len(unicos)
        out[vid] = unicos
    return out, stats


def disponiveis(regs: list[Registro], T: float) -> list[Registro]:
    """Regra de corte da SMTR: observado antes de T e recebido em minuto anterior a T."""
    return [r for r in regs if r.t < T and r.m < T]
