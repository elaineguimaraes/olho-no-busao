"""Calibração no histórico: tempo típico entre pontos consecutivos.

Lê as chegadas observadas de outros sábados (historico/chegadas-observadas-*.csv.gz) e guarda a mediana
do tempo entre dois pontos seguidos de um mesmo veículo no mesmo traçado (inclui o tempo parado no ponto).
É o "treinamento" do motor: sem fine-tuning, só estatística por trecho.

Uso: python -m app.motor.calibracao [arquivos...] --saida var/calibracao.json
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import statistics
from pathlib import Path

from app.motor.geo import abrir, ts

HIST = Path("data/builders-day-rio/mobilidade/historico")
CALIB_PADRAO = Path("var/calibracao.json")


def calibrar(arquivos: list[str]) -> dict:
    por_veiculo: dict[tuple, list] = collections.defaultdict(list)
    for arq in arquivos:
        with abrir(arq) as f:
            for r in csv.DictReader(f):
                por_veiculo[(arq, r["id_veiculo"], r["shape_id"])].append((ts(r["chegada_observada"]), int(r["stop_sequence"]), r["stop_id"]))
    trechos: dict[str, list[float]] = collections.defaultdict(list)
    for regs in por_veiculo.values():
        regs.sort()
        for (t0, s0, a), (t1, s1, b) in zip(regs, regs[1:]):
            if s1 > s0 and 0 < t1 - t0 <= 900:
                trechos[f"{a}|{b}"].append(t1 - t0)
    return {
        "trechos": {k: round(statistics.median(v), 1) for k, v in trechos.items()},
        "amostras": {k: len(v) for k, v in trechos.items()},
        "arquivos": [Path(a).name for a in arquivos],
    }


def carregar_calibracao(caminho: Path | str = CALIB_PADRAO) -> dict:
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivos", nargs="*", default=sorted(str(p) for p in HIST.glob("chegadas-observadas-*.csv.gz")))
    ap.add_argument("--saida", default=str(CALIB_PADRAO))
    a = ap.parse_args()
    c = calibrar(a.arquivos)
    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(c, f)
    print(f"{len(c['trechos'])} trechos calibrados de {c['arquivos']} -> {a.saida}")
