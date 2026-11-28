"""Instâncias únicas do motor para a API e o WhatsApp (carregadas na primeira chamada)."""
from functools import lru_cache
from pathlib import Path

from app.motor.calibracao import CALIB_PADRAO, carregar_calibracao
from app.motor.gtfs import Gtfs, carregar_gtfs
from app.motor.previsao import Previsor


@lru_cache
def gtfs() -> Gtfs:
    return carregar_gtfs()


@lru_cache
def previsor() -> Previsor:
    calib = carregar_calibracao() if Path(CALIB_PADRAO).exists() else {"trechos": {}}
    return Previsor(gtfs(), calib)
