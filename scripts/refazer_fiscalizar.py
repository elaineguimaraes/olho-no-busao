"""Refaz a triagem da IA nas denúncias que o GPS não mede (nao_verificavel) e ainda sem decisão do servidor.

Depois da recomendação "fiscalizar" (lotação, conservação, conduta, acessibilidade), as triagens antigas ficaram
como "inconclusiva". Este script chama o verificador de novo (mesmo achado gravado, nada do GPS é recalculado)
e grava uma NOVA verificação, sem apagar a antiga (trilha de auditoria).

Uso (console do container): python scripts/refazer_fiscalizar.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlmodel import Session, select  # noqa: E402

from app.db import engine, init_db  # noqa: E402
from app.models import Decisao, Denuncia, Recomendacao, Verificacao  # noqa: E402
from app.motor import regras  # noqa: E402
from app.servicos.verificacao import gravar_triagem  # noqa: E402


def main() -> None:
    init_db()
    refeitas = 0
    with Session(engine) as s:
        for den in s.exec(select(Denuncia).where(Denuncia.demonstracao == False)).all():  # noqa: E712
            if s.exec(select(Decisao.id).where(Decisao.denuncia_id == den.id)).first():
                continue
            v = s.exec(select(Verificacao).where(Verificacao.denuncia_id == den.id)
                       .order_by(Verificacao.criada_em.desc(), Verificacao.id.desc())).first()
            gps = getattr(v.resultado_gps, "value", v.resultado_gps) if v else None
            tipo = getattr(den.tipo, "value", den.tipo)
            if not v or v.recomendacao == Recomendacao.fiscalizar \
                    or (gps != "nao_verificavel" and tipo not in ("lotacao", "conservacao", "conduta")):
                continue
            achado = regras.Achado(gps, v.confianca_detector or 1.0, v.evidencia or "",
                                   modelo=v.modelo_detector or "regras-gps-v1")
            nova = gravar_triagem(s, den, achado)
            print(f"{den.protocolo}: {getattr(nova.recomendacao, 'value', nova.recomendacao)} ({nova.modelo_triagem})")
            refeitas += 1
    print(f"triagens refeitas: {refeitas}")


if __name__ == "__main__":
    main()
