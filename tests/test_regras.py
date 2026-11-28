"""Regras de verificação (regras-gps-v1) num traçado sintético: reta de 3 km, ponto P2 no km 2."""
import numpy as np

from app.motor import regras as R
from app.motor.geo import KX, LAT0, ts
from app.motor.gps import Registro
from app.motor.gtfs import Gtfs

Q = ts("2026-11-21T14:00:00Z")      # 11h no Rio
REF = Q + 900


def lon(m):
    return m / KX - 43.2


def gtfs():
    pontos = {f"P{k}": (f"Ponto {k}", LAT0, lon(1000 * k)) for k in (1, 2, 3)}
    return Gtfs(pontos=pontos, tracados={"s1": (np.array([0.0, 3000.0]), np.array([0.0, 0.0]), np.array([0.0, 3000.0]))},
                info={"s1": ("999", "R", "0", "Fim")}, seq={"s1": [(1, "P1"), (2, "P2"), (3, "P3")]},
                freq={"s1": [(True, 10 * 3600, 12 * 3600, 600)]})   # um ônibus a cada 10 min


def trilha(vid, pontos, shape="s1", lat=LAT0):
    """pontos: [(segundos relativos a Q, metro no traçado, velocidade informada)]"""
    return {vid: [Registro(Q + s, lat, lon(m), shape, "999", v, Q + s - 30) for s, m, v in pontos]}


def test_passou_direto_confirmado_quando_cruza_rapido_sem_parar():
    gps = trilha("A1", [(-20, 1800, 40), (0, 2000, 40), (15, 2160, 40)])
    a = R.verificar(gtfs(), gps, "passou_direto", "999", Q, REF, stop_id="P2")
    assert a.resultado == "confirmada" and "A1" in a.evidencia


def test_passou_direto_sem_evidencia_quando_parou_no_ponto():
    gps = trilha("A1", [(-30, 1900, 20), (-10, 1990, 2), (10, 1995, 0), (30, 2010, 3), (45, 2150, 30)])
    assert R.verificar(gtfs(), gps, "passou_direto", "999", Q, REF, stop_id="P2").resultado == "sem_evidencia"


def test_passou_direto_inconclusivo_com_buraco_no_gps():
    gps = trilha("A1", [(-50, 1700, 30), (40, 2300, 30)])
    assert R.verificar(gtfs(), gps, "passou_direto", "999", Q, REF, stop_id="P2").resultado == "inconclusiva"


def test_regra_de_corte_nas_regras():
    gps = trilha("A1", [(-20, 1800, 40), (0, 2000, 40), (15, 2160, 40)])
    # verificando antes de os registros chegarem ao servidor: nada disponível
    assert R.verificar(gtfs(), gps, "passou_direto", "999", Q, Q - 40, stop_id="P2").resultado == "inconclusiva"


def test_demora_confirmada_com_espera_muito_acima_do_programado():
    gps = {}
    gps |= trilha("A1", [(-3000, 1900, 30), (-2985, 2100, 30)])    # passou 50 min antes
    gps |= trilha("A2", [(-2400, 1900, 30), (-2385, 2100, 30)])    # 40 min antes; depois nada
    a = R.verificar(gtfs(), gps, "demora", "999", Q, REF, stop_id="P2")
    assert a.resultado == "confirmada" and a.dados["intervalo_planejado_s"] == 600


def test_demora_sem_evidencia_com_intervalo_normal():
    gps = {}
    for i, s in enumerate(range(-3540, 0, 480)):
        gps |= trilha(f"B{i}", [(s, 1900, 30), (s + 15, 2100, 30)])
    assert R.verificar(gtfs(), gps, "demora", "999", Q, REF, stop_id="P2").resultado == "sem_evidencia"


def test_desvio_exige_andar_fora_do_tracado():
    longe = LAT0 + 0.01   # ~1,1 km ao norte
    andando = trilha("A1", [(s, m, 30) for s, m in [(-300, 0), (-280, 300), (-260, 600), (-240, 900)]], lat=longe)
    parado = trilha("A2", [(s, 0, 0) for s in (-300, -280, -260, -240)], lat=longe)
    assert R.verificar(gtfs(), andando, "desvio", "999", Q, REF).resultado == "confirmada"
    assert R.verificar(gtfs(), parado, "desvio", "999", Q, REF).resultado == "sem_evidencia"


def test_tipos_que_o_gps_nao_mede():
    assert R.verificar(gtfs(), {}, "lotacao", "999", Q, REF).resultado == "nao_verificavel"
    assert R.verificar(gtfs(), {}, "demora", None, Q, REF).resultado == "inconclusiva"


def test_veiculos_proximos_ordena_por_distancia():
    gps = trilha("PERTO", [(-30, 2000, 20)]) | trilha("LONGE", [(-30, 2400, 20)])
    v = R.veiculos_proximos(gtfs(), gps, "999", LAT0, lon(2000), Q, REF)
    assert [x["id_veiculo"] for x in v] == ["PERTO", "LONGE"]
