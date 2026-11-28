"""Monta eventos.csv e decisoes.csv da entrega a partir do banco (só dados reais, nunca o seed).

eventos.csv = eventos proativos do GPS (ev-NNNN, de gerar_eventos.py) + denúncias verificadas (id = protocolo),
para que cada linha de decisoes.csv aponte para um evento existente.

Uso (raiz do projeto, com DATABASE_URL do banco de produção no ambiente ou no .env):
    python scripts/montar_entrega.py && python scripts/validar_entrega.py
"""
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlmodel import Session  # noqa: E402

from app.db import engine, init_db  # noqa: E402
from app.servicos.exportar import COLUNAS_EVENTOS, decisoes_csv, eventos_csv  # noqa: E402


def main() -> None:
    proativos = []
    if os.path.exists("eventos.csv"):
        with open("eventos.csv", encoding="utf-8", newline="") as f:
            proativos = [l for l in csv.DictReader(f) if not l["id_evento"].startswith("FO-")]
    init_db()
    with Session(engine) as s:
        denuncias = list(csv.DictReader(io.StringIO(eventos_csv(s, demonstracao=False))))
        decisoes = decisoes_csv(s, demonstracao=False)
    with open("eventos.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS_EVENTOS, lineterminator="\n")
        w.writeheader()
        w.writerows(proativos + denuncias)
    with open("decisoes.csv", "w", encoding="utf-8", newline="") as f:
        f.write(decisoes)
    print(f"eventos.csv: {len(proativos)} proativos + {len(denuncias)} denúncias; "
          f"decisoes.csv: {decisoes.count(chr(10)) - 1} decisões")


if __name__ == "__main__":
    main()
