"""Utilidades de tempo, leitura e geometria do motor.

A projeção sobre o traçado segue o mesmo método das chegadas observadas da organização
(data/builders-day-rio/mobilidade/scripts/chegadas_observadas.py), para medirmos posição
e chegada do mesmo jeito que o gabarito.
"""
from __future__ import annotations

import datetime as dt
import gzip
import lzma
import math

import numpy as np

LAT0 = -22.9
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540


def abrir(caminho: str):
    """Abre .xz, .gz ou texto puro."""
    caminho = str(caminho)
    if caminho.endswith(".xz"):
        return lzma.open(caminho, "rt", encoding="utf-8")
    if caminho.endswith(".gz"):
        return gzip.open(caminho, "rt", encoding="utf-8")
    return open(caminho, encoding="utf-8")


def ts(s: str) -> float:
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def iso(t: float) -> str:
    return dt.datetime.fromtimestamp(round(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def xy(lat, lon):
    """Coordenadas planas em metros (aproximação local, boa para o município do Rio)."""
    return (np.asarray(lon, float) + 43.2) * KX, (np.asarray(lat, float) - LAT0) * KY


def dist_m(lat1, lon1, lat2, lon2) -> float:
    x1, y1 = xy(lat1, lon1)
    x2, y2 = xy(lat2, lon2)
    return float(np.hypot(x2 - x1, y2 - y1))


def projeta(px: float, py: float, shp, prev: float | None = None, janela=(-150, 2500)):
    """Distância ao longo do traçado do ponto mais próximo. Devolve (distancia, afastamento)."""
    x, y, d = shp
    ax, ay, bx, by = x[:-1], y[:-1], x[1:], y[1:]
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    l2[l2 == 0] = 1e-9
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / l2, 0, 1)
    qx, qy = ax + t * vx, ay + t * vy
    off = np.hypot(px - qx, py - qy)
    along = d[:-1] + t * np.sqrt(l2)
    if prev is not None:
        m = (along >= prev + janela[0]) & (along <= prev + janela[1])
        if m.any() and off[m].min() <= 60:
            i = np.flatnonzero(m)[np.argmin(off[m])]
            return float(along[i]), float(off[i])
    i = int(np.argmin(off))
    return float(along[i]), float(off[i])
