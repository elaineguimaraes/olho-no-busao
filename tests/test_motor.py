"""Motor: regra de corte, limpeza do GPS e previsão num traçado sintético (sem o dataset)."""
import gzip
import json

import numpy as np

from app.motor.geo import KX, KY, LAT0, ts
from app.motor.gps import Registro, disponiveis, ler_gps
from app.motor.gtfs import Gtfs
from app.motor.previsao import Previsor

T = ts("2026-11-21T14:10:00Z")


def reg(t, m, lat=-22.9, lon=-43.2, shape="s1"):
    return Registro(t, lat, lon, shape, "999", 0.0, m)


def test_regra_de_corte_exige_datetime_e_minuto_anteriores():
    regs = [
        reg(T - 30, T - 60),   # observado e recebido antes: disponível
        reg(T - 20, T),        # observado antes, mas recebido no minuto de T: fora
        reg(T + 5, T - 60),    # observado depois de T: fora
    ]
    assert disponiveis(regs, T) == [regs[0]]


def test_limpeza_descarta_relogio_errado_e_repetidos(tmp_path):
    base = {"id_veiculo": "A1", "servico": "999", "latitude": -22.9, "longitude": -43.2, "shape_id": "s1"}
    linha = {"minuto_utc": "2026-11-21T14:00:00Z", "registros": [
        {**base, "datetime": "2026-11-21T13:59:50Z"},
        {**base, "datetime": "2026-11-21T13:59:50Z"},          # repetido
        {**base, "datetime": "2026-11-21T11:00:00Z"},          # relógio 3 h atrasado
        {**base, "datetime": "2026-11-21T13:59:40Z", "latitude": None},
    ]}
    arq = tmp_path / "gps.jsonl.gz"
    with gzip.open(arq, "wt", encoding="utf-8") as f:
        f.write(json.dumps(linha) + "\n")
    gps, stats = ler_gps([str(arq)])
    assert len(gps["A1"]) == 1
    assert stats["repetidos"] == 1 and stats["relogio_errado"] == 1 and stats["sem_posicao"] == 1


def _gtfs_reta():
    """Traçado reto de 3 km para leste, com pontos a 1, 2 e 3 km."""
    x = np.array([0.0, 3000.0])
    y = np.array([0.0, 0.0])
    d = np.array([0.0, 3000.0])
    lon = lambda m: m / KX - 43.2  # noqa: E731
    pontos = {f"P{k}": (f"Ponto {k}", LAT0, lon(1000 * k)) for k in (1, 2, 3)}
    return Gtfs(pontos=pontos, tracados={"s1": (x, y, d)}, info={"s1": ("999", "R", "0", "Fim")},
                seq={"s1": [(1, "P1"), (2, "P2"), (3, "P3")]})


def test_previsao_soma_trechos_calibrados():
    g = _gtfs_reta()
    prev = Previsor(g, {"trechos": {"P1|P2": 120.0, "P2|P3": 180.0}})
    lon = lambda m: m / KX - 43.2  # noqa: E731
    regs = [reg(T - 40, T - 60, LAT0, lon(900)), reg(T - 10, T - 60, LAT0, lon(1500))]
    # do km 1,5 ao P3: metade do trecho P1-P2 (60 s) + P2-P3 (180 s)
    assert abs(prev.prever(regs, T, "P3") - (T - 10 + 240)) < 2
    assert prev.prever(regs, T, "P1") is None or prev.prever(regs, T, "P1") >= T  # ponto já passado não volta no tempo


def test_previsao_ignora_registro_ainda_nao_recebido():
    g = _gtfs_reta()
    prev = Previsor(g, {"trechos": {"P1|P2": 120.0, "P2|P3": 180.0}})
    lon = lambda m: m / KX - 43.2  # noqa: E731
    regs = [reg(T - 100, T - 120, LAT0, lon(1100)), reg(T - 5, T, LAT0, lon(2500))]  # o 2º só chega no minuto T
    r = prev.prever(regs, T, "P3")
    assert r > T - 5 + 180  # previsão a partir do km 1,1, não do km 2,5
    assert KY > 0
