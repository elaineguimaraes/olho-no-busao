"""Monta eventos.csv e decisoes.csv da entrega a partir do banco (só dados reais, nunca o seed).

eventos.csv = eventos proativos do GPS (ev-NNNN, de gerar_eventos.py) + denúncias verificadas (id = protocolo),
para que cada linha de decisoes.csv aponte para um evento existente. Alerta proativo importado para o banco
(scripts/importar_alertas.py, protocolo = id_evento) não duplica: a linha do banco substitui a do arquivo.

Uso A (raiz do projeto, com DATABASE_URL do banco de produção no ambiente ou no .env):
    python scripts/montar_entrega.py && python scripts/validar_entrega.py

Uso B (sem acesso ao banco: baixe os dois CSVs pelos botões "Baixar" do painel, com o token, e rode local):
    python scripts/montar_entrega.py --do-portal ~/Downloads/eventos.csv ~/Downloads/decisoes.csv
    python scripts/validar_entrega.py
"""
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.servicos.exportar import COLUNAS_EVENTOS, decisoes_csv, eventos_csv  # noqa: E402


def juntar(proativos: list[dict], do_banco: list[dict]) -> list[dict]:
    """Proativos do arquivo + linhas do banco; a linha do banco substitui a do arquivo com o mesmo id_evento."""
    ids_banco = {l["id_evento"] for l in do_banco}
    return [l for l in proativos if l["id_evento"] not in ids_banco] + do_banco


def _do_banco() -> tuple[list[dict], str]:
    from sqlmodel import Session

    from app.db import engine, init_db

    init_db()
    with Session(engine) as s:
        return list(csv.DictReader(io.StringIO(eventos_csv(s, demonstracao=False)))), decisoes_csv(s, demonstracao=False)


def _do_portal(arq_eventos: str, arq_decisoes: str) -> tuple[list[dict], str]:
    """CSVs baixados pelo painel (GET /api/exportar/*.csv, já só com dados reais)."""
    with open(arq_eventos, encoding="utf-8-sig", newline="") as f:
        eventos = list(csv.DictReader(f))
    with open(arq_decisoes, encoding="utf-8-sig", newline="") as f:
        decisoes = f.read().replace(chr(13) + chr(10), chr(10))
    return eventos, decisoes


def main() -> None:
    proativos = []
    if os.path.exists("eventos.csv"):
        with open("eventos.csv", encoding="utf-8", newline="") as f:
            proativos = [l for l in csv.DictReader(f) if not l["id_evento"].startswith("FO-")]
    if len(sys.argv) == 4 and sys.argv[1] == "--do-portal":
        denuncias, decisoes = _do_portal(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 1:
        denuncias, decisoes = _do_banco()
    else:
        sys.exit("uso: montar_entrega.py [--do-portal EVENTOS.csv DECISOES.csv]")
    with open("eventos.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS_EVENTOS, lineterminator="\n")
        w.writeheader()
        linhas = juntar(proativos, denuncias)
        w.writerows(linhas)
    with open("decisoes.csv", "w", encoding="utf-8", newline="") as f:
        f.write(decisoes)
    print(f"eventos.csv: {len(linhas) - len(denuncias)} proativos do arquivo + {len(denuncias)} do banco "
          f"(denúncias e alertas triados); "
          f"decisoes.csv: {decisoes.count(chr(10)) - 1} decisões")


if __name__ == "__main__":
    main()
