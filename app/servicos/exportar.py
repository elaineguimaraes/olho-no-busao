"""Exportação de eventos.csv (por padrão só dados reais: o seed nunca vai para a entrega) e decisoes.csv nos formatos de referencias/modelo-*.csv, com id_evento = protocolo.

- eventos.csv: uma linha por denúncia já verificada (cidadão ou alerta do GPS), com a verificação mais recente.
- decisoes.csv: uma linha por denúncia com decisão vigente (a última) e triagem do agente verificador.
  A trilha completa de decisões fica no detalhe da denúncia; aqui vai só a decisão que vale,
  para que a concordância do arquivo seja a mesma do painel.
"""
import csv
import io
from typing import Optional

from sqlmodel import Session, select

from app.models import Decisao, Denuncia, Origem, Verificacao
from app.servicos.tempo import iso_z

COLUNAS_EVENTOS = ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id",
                   "descricao", "evidencia", "confianca", "modelo_detector"]
COLUNAS_DECISOES = ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao",
                    "texto_sugerido", "justificativa", "decisao_humana", "operador", "decidido_em", "texto_final"]


def _v(x) -> str:
    if x is None:
        return ""
    return x.value if hasattr(x, "value") else str(x)


def _num(x: Optional[float]) -> str:
    return "" if x is None else f"{x:.2f}"


def _csv(colunas: list[str], linhas: list[list[str]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(colunas)
    w.writerows(linhas)
    return buf.getvalue()


def _denuncias(session: Session, demonstracao: Optional[bool]) -> list[Denuncia]:
    q = select(Denuncia)
    if demonstracao is not None:
        q = q.where(Denuncia.demonstracao == demonstracao)
    return list(session.exec(q.order_by(Denuncia.criada_em, Denuncia.id)))


def _agrupar(session: Session, modelo, ordem) -> dict[int, list]:
    grupos: dict[int, list] = {}
    for item in session.exec(select(modelo).order_by(*ordem)):
        grupos.setdefault(item.denuncia_id, []).append(item)
    return grupos


def eventos_csv(session: Session, demonstracao: Optional[bool] = False) -> str:
    verifs = _agrupar(session, Verificacao, (Verificacao.criada_em, Verificacao.id))
    linhas = []
    for d in _denuncias(session, demonstracao):
        if d.id not in verifs:
            continue
        v = verifs[d.id][-1]
        # alerta do GPS: detectado_em é o instante da detecção original (= ocorrido_em), não o da importação
        detectado = d.ocorrido_em if d.origem == Origem.gps else v.criada_em
        linhas.append((detectado, [d.protocolo, iso_z(detectado), _v(d.tipo), d.servico, _v(d.id_veiculo),
                                     _v(d.stop_id), d.descricao, v.evidencia, _num(v.confianca_detector),
                                     v.modelo_detector]))
    linhas.sort(key=lambda x: x[0])
    return _csv(COLUNAS_EVENTOS, [l for _, l in linhas])


def decisoes_avaliadas(session: Session, demonstracao: Optional[bool]) -> list[tuple[Denuncia, Decisao, Verificacao]]:
    """Linhas de decisoes.csv: decisão vigente (a última) de cada denúncia ou alerta, com a verificação vigente no
    momento da decisão e triagem do agente. É a mesma base da concordância IA × servidor do painel."""
    verifs = _agrupar(session, Verificacao, (Verificacao.criada_em, Verificacao.id))
    decs = _agrupar(session, Decisao, (Decisao.decidido_em, Decisao.id))
    linhas = []
    for d in _denuncias(session, demonstracao):
        if d.id not in decs or d.id not in verifs:
            continue
        dec = decs[d.id][-1]
        # verificação vigente no momento da decisão (a mais recente até decidido_em)
        anteriores = [v for v in verifs[d.id] if v.criada_em <= dec.decidido_em]
        v = (anteriores or verifs[d.id])[-1]
        if not v.modelo_triagem:  # sem triagem do agente não há decisão sobre recomendação a exportar
            continue
        linhas.append((d, dec, v))
    return linhas


def decisoes_csv(session: Session, demonstracao: Optional[bool] = False) -> str:
    linhas = []
    for d, dec, v in decisoes_avaliadas(session, demonstracao):
        texto_final = _v(dec.resultado_final) + (f": {dec.observacao}" if dec.observacao else "")
        linhas.append((dec.decidido_em, [
            d.protocolo, iso_z(v.criada_em), v.modelo_triagem, _num(v.confianca_triagem), _v(v.recomendacao),
            "", _v(v.justificativa), _v(dec.decisao_humana), dec.operador, iso_z(dec.decidido_em), texto_final,
        ]))
    linhas.sort(key=lambda x: x[0])
    return _csv(COLUNAS_DECISOES, [l for _, l in linhas])
