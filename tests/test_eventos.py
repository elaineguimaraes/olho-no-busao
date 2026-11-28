"""Detector proativo (app/motor/eventos.py) num traçado sintético: reta de 3 km, pontos P1..P3, 1 ônibus a cada 10 min."""
from app.motor import eventos as E
from app.motor.gps import Registro
from app.servicos.exportar import COLUNAS_EVENTOS
from tests.test_regras import LAT0, Q, gtfs, lon


def viagem(vid, saida, vel_ms=10.0, passo=15, ate=3000):
    """Ônibus andando no traçado s1 do metro 0 ao fim, a partir de Q + saida (recebido no próprio minuto)."""
    regs, s, m = [], 0, 0.0
    while m <= ate:
        t = Q + saida + s
        regs.append(Registro(t, LAT0, lon(m), "s1", "999", vel_ms * 3.6, (t // 60) * 60))
        s += passo
        m += vel_ms * passo
    return {vid: regs}


def test_buraco_detectado_com_evidencia_e_regra_de_corte():
    gps = viagem("A1", 0) | viagem("A2", 1800)        # 30 min entre os dois; programado 10 min
    evs = [e for e in E.detectar(gtfs(), gps, "teste.jsonl") if e.tipo == "buraco"]
    assert len(evs) == 1                               # o mesmo buraco não se repete em cada ponto
    e = evs[0]
    assert e.servico == "999" and "A1" in e.evidencia and "A2" in e.evidencia and "30 min" in e.descricao
    # detectado depois que a passagem de A2 ficou disponível (datetime e minuto_utc < T)
    cruz = E.cruzamentos_do_tracado(gtfs(), "s1", viagem("A2", 1800))
    c = next(c for c in cruz if c.stop_id == e.stop_id)
    assert e.detectado_em > c.disponivel_em >= c.t and e.detectado_em % 60 == 0


def test_sem_buraco_com_intervalo_normal():
    gps = viagem("A1", 0) | viagem("A2", 600) | viagem("A3", 1200)
    assert not [e for e in E.detectar(gtfs(), gps, "t") if e.tipo == "buraco"]


def test_buraco_nao_e_inventado_quando_um_onibus_passa_com_gps_falhando():
    falho = viagem("A2", 900, passo=150)               # registros a cada 150 s: cruzamento incerto
    gps = viagem("A1", 0) | falho | viagem("A3", 1800)
    assert not [e for e in E.detectar(gtfs(), gps, "t") if e.tipo == "buraco"]


def test_comboio_dois_onibus_juntos_em_varios_pontos():
    g = gtfs()
    g.seq["s1"] = [(k, f"P{k}") for k in range(1, 9)]
    g.pontos.update({f"P{k}": (f"Ponto {k}", LAT0, lon(350 * k)) for k in range(1, 9)})
    g._no_tracado.clear()
    gps = viagem("A1", 0) | viagem("A2", 40)
    evs = [e for e in E.detectar(g, gps, "t") if e.tipo == "comboio"]
    assert len(evs) == 1 and evs[0].id_veiculo == "A1" and "A2" in evs[0].evidencia
    longe = viagem("A1", 0) | viagem("A2", 400)
    assert not [e for e in E.detectar(g, longe, "t") if e.tipo == "comboio"]


def test_desvio_respeita_o_instante_de_deteccao():
    longe = LAT0 + 0.01
    regs = [Registro(Q + s, longe, lon(m), "s1", "999", 30, Q + s - 30) for s, m in [(0, 0), (20, 300), (40, 600), (60, 900)]]
    gps = {"D1": regs}
    assert [e.tipo for e in E.detectar(gtfs(), gps, "t", [Q + 600])] == ["desvio"]
    assert E.detectar(gtfs(), gps, "t", [Q + 10]) == []   # em T = Q+10 os registros ainda não tinham chegado


def test_linha_csv_no_formato_do_modelo_e_limite():
    gps = viagem("A1", 0) | viagem("A2", 1800)
    evs = E.detectar(gtfs(), gps, "t")
    linha = evs[0].linha_csv("ev-0001")
    assert len(linha) == len(COLUNAS_EVENTOS) and linha[1].endswith("Z") and linha[-1] == "regras-gps-v1"
    assert len(E.limitar(evs * 5, 2)) == 2
