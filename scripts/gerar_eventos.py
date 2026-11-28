"""Gera eventos.csv (Nível 2) no formato de referencias/modelo-eventos.csv, a partir do GPS do caso principal.

Uso (na raiz):
  python scripts/gerar_eventos.py [--gps <arquivos>] [--saida eventos.csv] [--por-linha 1] [--passo-desvio 20]

Detector por regras (regras-gps-v1, app/motor/eventos.py): buraco de intervalo, comboio e desvio.
Regra de corte: cada evento sai com detectado_em = T e só usa registros com datetime < T e minuto_utc < T.
Evento não é fato: é candidato com evidência e confiança. O volume é limitado por linha e tipo (--por-linha).
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.motor.eventos import detectar, limitar  # noqa: E402
from app.motor.gps import ler_gps  # noqa: E402
from app.motor.gtfs import carregar_gtfs  # noqa: E402
from app.servicos.exportar import COLUNAS_EVENTOS  # noqa: E402

CASO = Path("data/builders-day-rio/mobilidade/caso-principal")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--gps", nargs="+", default=[str(CASO / "gps-sabado-a.jsonl.xz"), str(CASO / "gps-sabado-b.jsonl.xz")])
    ap.add_argument("--saida", default="eventos.csv")
    ap.add_argument("--por-linha", type=int, default=1, help="máximo de eventos por linha e tipo, em cada arquivo")
    ap.add_argument("--passo-desvio", type=int, default=20, help="minutos entre as rodadas do detector de desvio")
    a = ap.parse_args()
    t0 = time.time()
    gtfs = carregar_gtfs()
    todos = []
    for caminho in a.gps:
        gps, stats = ler_gps([caminho])
        ms = [r.m for regs in gps.values() for r in regs]
        fim = max(ms) + 60                  # o arquivo termina antes deste instante
        ini = min(ms)
        passo = a.passo_desvio * 60
        instantes = [fim - k * passo for k in range(int((fim - ini - 1200) // passo) + 1)]
        print(f"{Path(caminho).name}: {len(gps)} veículos lidos em {time.time() - t0:.0f}s | limpeza: {dict(stats)}", flush=True)
        evs = detectar(gtfs, gps, Path(caminho).name, instantes)
        brutos = collections.Counter(e.tipo for e in evs)
        evs = limitar(evs, a.por_linha)
        print(f"  detectados: {dict(brutos)} | após limite por linha: {dict(collections.Counter(e.tipo for e in evs))} "
              f"| {time.time() - t0:.0f}s", flush=True)
        todos += evs
        del gps
    todos.sort(key=lambda e: (e.detectado_em, e.servico, e.tipo))
    with open(a.saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUNAS_EVENTOS)
        for i, e in enumerate(todos, 1):
            w.writerow(e.linha_csv(f"ev-{i:04d}"))
    print(f"{len(todos)} eventos -> {a.saida} em {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
