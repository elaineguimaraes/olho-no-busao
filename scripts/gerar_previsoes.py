"""Gera um arquivo de previsões no formato oficial (feita_em,id_veiculo,stop_id,chegada_prevista).

Uso:
  python scripts/gerar_previsoes.py --gps <arquivos> --pedidos <pedidos.csv> --saida <saida.csv> [--calibracao var/calibracao.json]

Responde todos os pedidos. Pedido sem posição utilizável sai em branco (e é contado no resumo).
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.motor.calibracao import CALIB_PADRAO, carregar_calibracao  # noqa: E402
from app.motor.geo import iso, ts  # noqa: E402
from app.motor.gps import disponiveis, ler_gps  # noqa: E402
from app.motor.gtfs import carregar_gtfs  # noqa: E402
from app.motor.previsao import Previsor  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--gps", nargs="+", required=True)
    ap.add_argument("--pedidos", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--calibracao", default=str(CALIB_PADRAO))
    a = ap.parse_args()
    t0 = time.time()
    with open(a.pedidos, newline="", encoding="utf-8-sig") as f:
        pedidos = list(csv.DictReader(f))
    veiculos = {p["id_veiculo"] for p in pedidos}
    gtfs = carregar_gtfs()
    prev = Previsor(gtfs, carregar_calibracao(a.calibracao))
    gps, stats = ler_gps(a.gps, veiculos)
    print(f"GTFS e GPS lidos em {time.time() - t0:.0f}s | limpeza: {dict(stats)}")
    cache: dict = {}
    vazias = collections.Counter()
    with open(a.saida, "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(["feita_em", "id_veiculo", "stop_id", "chegada_prevista"])
        for p in pedidos:
            T = ts(p["feita_em"])
            chave = (p["id_veiculo"], T)
            if chave not in cache:
                disp = disponiveis(gps.get(p["id_veiculo"], []), T)
                cache[chave] = (disp, prev.posicao(disp))
            disp, pos = cache[chave]
            r = prev.prever_disp(disp, T, p["stop_id"], pos)
            if r is None:
                vazias["sem_gps" if not disp else "sem_previsao"] += 1
            w.writerow([p["feita_em"], p["id_veiculo"], p["stop_id"], iso(r) if r else ""])
    print(f"{len(pedidos)} pedidos -> {a.saida} em {time.time() - t0:.0f}s | em branco: {dict(vazias)}")


if __name__ == "__main__":
    main()
