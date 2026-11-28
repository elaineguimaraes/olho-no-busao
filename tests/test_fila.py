"""Fila de verificação: denúncia parada é verificada; verificada com GPS fora é reconferida quando ele volta."""
from datetime import timedelta

from app.models import Denuncia, StatusDenuncia, Verificacao
from app.motor.regras import Achado
from app.servicos import fila, verificacao
from app.servicos.tempo import agora_utc_naive


def _den(session, status, minutos_atras):
    d = Denuncia(tipo="demora", servico="999", descricao="x", status=status,
                 criada_em=agora_utc_naive() - timedelta(minutes=minutos_atras),
                 ocorrido_em=agora_utc_naive() - timedelta(minutes=minutos_atras))
    session.add(d)
    session.commit()
    session.refresh(d)
    return d


def test_fila_pega_parada_e_gps_fora(session, monkeypatch):
    parada = _den(session, StatusDenuncia.verificando, 10)
    recente = _den(session, StatusDenuncia.recebida, 0)            # thread ainda pode estar rodando
    gps_fora = _den(session, StatusDenuncia.aguardando_decisao, 5)
    session.add(Verificacao(denuncia_id=gps_fora.id, resultado_gps="inconclusiva", evidencia=f"{fila.MARCA_GPS_FORA} ...",
                            modelo_detector="regras-gps-v1", confianca_detector=0.1))
    session.commit()
    paradas, reconferir = fila.pendentes(session)
    assert paradas == [parada.id] and reconferir == [gps_fora.id] and recente.id not in paradas

    chamadas = []
    monkeypatch.setattr(verificacao, "verificar_denuncia", lambda s, did: chamadas.append(did))
    monkeypatch.setattr(verificacao, "refazer_triagens_pendentes", lambda s: (0, 0))
    monkeypatch.setattr(fila.aovivo, "gps_fora", lambda: True)
    fila.rodada(session)
    assert chamadas == [parada.id]                                  # GPS ainda fora: não reconfere
    monkeypatch.setattr(fila.aovivo, "gps_fora", lambda: False)
    fila.rodada(session)
    assert chamadas == [parada.id, parada.id, gps_fora.id]
