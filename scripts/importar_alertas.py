"""Leva os alertas proativos do GPS de maior confiança (eventos.csv) para o fluxo das denúncias.

Cada alerta vira uma Denuncia com origem=gps e protocolo = id_evento ("ev-0001"), mais uma Verificacao
com o achado do detector (regras-gps-v1, resultado confirmada, evidência e confiança do CSV) e a triagem
do agente verificador (MODELO_VERIFICADOR, sem fallback: se o modelo falhar, a triagem fica pendente e a
próxima execução deste script a refaz). O status fica
aguardando_decisao, e o servidor decide no portal como em qualquer denúncia.

- Dados reais (GPS histórico da SMTR): demonstracao=False. Nenhum dado de cidadão.
- Regra de corte: nada é recalculado aqui; o achado é o do detector, que já respeitou o corte em
  detectado_em (app/motor/eventos.py).
- Escolha: os N de maior confiança, equilibrando os tipos (rodízio comboio/buraco/desvio).
- Idempotente: protocolo já existente é pulado. Linha suja (tipo, data ou confiança inválidos) é ignorada.

Uso (raiz do projeto, com DATABASE_URL do banco no ambiente ou no .env):
    python scripts/importar_alertas.py [--top 20] [--arquivo eventos.csv] [--sem-gtfs]
"""
from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlmodel import Session  # noqa: E402

from app.models import TIPOS_SO_GPS, Canal, Denuncia, Origem, StatusDenuncia, TipoDenuncia  # noqa: E402
from app.motor.regras import Achado  # noqa: E402
from app.servicos.denuncias import buscar  # noqa: E402
from app.servicos.tempo import agora_utc_naive  # noqa: E402
from app.servicos.verificacao import gravar_triagem, refazer_triagens_pendentes  # noqa: E402

log = logging.getLogger("importar_alertas")

TIPOS_ALERTA = {t.value for t in TIPOS_SO_GPS} | {TipoDenuncia.desvio.value}


def _data_utc(texto: str) -> datetime:
    d = datetime.fromisoformat(texto.strip().replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("data sem fuso")
    return d.astimezone(timezone.utc).replace(tzinfo=None)


def ler_alertas(caminho: str) -> tuple[list[dict], int]:
    """Linhas válidas de eventos.csv (id ev-*, tipo de alerta, data UTC, confiança 0..1) e quantas foram descartadas."""
    validas, sujas = [], 0
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f):
            try:
                id_evento = (linha.get("id_evento") or "").strip().lower()
                tipo = (linha.get("tipo") or "").strip()
                servico = (linha.get("servico") or "").strip()
                confianca = float(linha["confianca"])
                if not id_evento.startswith("ev-") or tipo not in TIPOS_ALERTA or not servico \
                        or not 0 <= confianca <= 1 or not (linha.get("evidencia") or "").strip():
                    raise ValueError
                validas.append({**linha, "id_evento": id_evento, "tipo": tipo, "servico": servico,
                                "confianca": confianca, "detectado_em": _data_utc(linha["detectado_em"])})
            except (KeyError, TypeError, ValueError):
                sujas += 1
    return validas, sujas


def escolher(alertas: list[dict], top: int) -> list[dict]:
    """Os `top` de maior confiança, em rodízio entre os tipos (empate: o mais antigo, depois o id)."""
    por_tipo: dict[str, list[dict]] = defaultdict(list)
    for a in alertas:
        por_tipo[a["tipo"]].append(a)
    filas = [sorted(v, key=lambda a: (-a["confianca"], a["detectado_em"], a["id_evento"]))
             for _, v in sorted(por_tipo.items())]
    escolhidos: list[dict] = []
    while len(escolhidos) < top and any(filas):
        for fila in filas:
            if fila and len(escolhidos) < top:
                escolhidos.append(fila.pop(0))
    return escolhidos


def importar(session: Session, alertas: list[dict], *, triar: Callable | None = None,
             nomes_pontos: dict[str, str] | None = None) -> tuple[int, int]:
    """Cria denúncia + verificação para cada alerta ainda não importado. Devolve (criados, pulados)."""
    criados = pulados = 0
    for a in alertas:
        if buscar(session, a["id_evento"]) is not None:
            pulados += 1
            continue
        stop_id = (a.get("stop_id") or "").strip() or None
        den = Denuncia(
            protocolo=a["id_evento"],
            criada_em=agora_utc_naive(),
            canal=Canal.gps,
            origem=Origem.gps,
            tipo=TipoDenuncia(a["tipo"]),
            descricao=(a.get("descricao") or "").strip()[:2000],
            servico=a["servico"],
            id_veiculo=(a.get("id_veiculo") or "").strip().upper() or None,
            ocorrido_em=a["detectado_em"],
            stop_id=stop_id,
            stop_name=(nomes_pontos or {}).get(stop_id) if stop_id else None,
            status=StatusDenuncia.verificando,
            demonstracao=False,
        )
        session.add(den)
        session.commit()
        session.refresh(den)
        achado = Achado("confirmada", a["confianca"], a["evidencia"].strip(),
                        modelo=(a.get("modelo_detector") or "").strip() or "regras-gps-v1")
        v = gravar_triagem(session, den, achado, triar)
        log.info("Alerta %s importado: %s linha %s, triagem=%s (%s)", den.protocolo, a["tipo"], den.servico,
                 getattr(v.recomendacao, "value", v.recomendacao), v.modelo_triagem)
        criados += 1
    return criados, pulados


def _nomes_pontos() -> dict[str, str]:
    try:
        from app.motor.servico import gtfs

        return {sid: p[0] for sid, p in gtfs().pontos.items()}
    except Exception as e:  # noqa: BLE001 sem GTFS o alerta entra sem o nome do ponto
        log.warning("GTFS indisponível (%s): alertas sem nome do ponto", type(e).__name__)
        return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=20, help="quantos alertas importar (padrão 20)")
    ap.add_argument("--arquivo", default="eventos.csv", help="eventos.csv do detector proativo")
    ap.add_argument("--sem-gtfs", action="store_true", help="não carrega o GTFS (alertas sem nome do ponto)")
    args = ap.parse_args()
    if args.top < 1:
        ap.error("--top precisa ser pelo menos 1")

    alertas, sujas = ler_alertas(args.arquivo)
    escolhidos = escolher(alertas, args.top)
    nomes = {} if args.sem_gtfs else _nomes_pontos()

    from app.db import engine, init_db

    init_db()
    with Session(engine) as s:
        criados, pulados = importar(s, escolhidos, nomes_pontos=nomes)
        refeitas, pendentes = refazer_triagens_pendentes(s)
    por_tipo = defaultdict(int)
    for a in escolhidos:
        por_tipo[a["tipo"]] += 1
    print(f"{len(alertas)} alertas válidos ({sujas} linhas descartadas); escolhidos {len(escolhidos)} "
          f"({dict(sorted(por_tipo.items()))}); criados {criados}, já existentes {pulados}; "
          f"triagens refeitas {refeitas}, ainda pendentes {pendentes}")
    if pendentes:
        sys.exit(1)


if __name__ == "__main__":
    main()
