"""GTFS planejado da SMTR: pontos, traçados, pontos de cada traçado e linhas de cada ponto.

A ligação com o GPS é pelo shape_id (o trip_id do GPS quase nunca existe no GTFS).
O resultado é guardado em cache (pickle) porque o stop_times.txt tem 85 MB.
"""
from __future__ import annotations

import collections
import csv
import io
import os
import pickle
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from app.motor.geo import projeta, xy

GTFS_PADRAO = Path("data/builders-day-rio/mobilidade/referencias/gtfs_schedule.zip")
CACHE_PADRAO = Path("var/gtfs-v2.pkl")


@dataclass
class Gtfs:
    pontos: dict[str, tuple[str, float, float]]          # stop_id -> (nome, lat, lon)
    tracados: dict[str, tuple]                            # shape_id -> (x, y, dist_acumulada)
    info: dict[str, tuple[str, str, str, str]]            # shape_id -> (servico, route_id, direction_id, destino)
    seq: dict[str, list[tuple[int, str]]]                 # shape_id -> [(stop_sequence, stop_id)]
    freq: dict[str, list[tuple[bool, int, int, int]]] = field(default_factory=dict)  # shape -> [(sabado, ini_s, fim_s, intervalo_s)]
    _no_tracado: dict = field(default_factory=dict, repr=False)

    def intervalo_planejado(self, shape_id: str, segundos_do_dia: int) -> int | None:
        """Intervalo programado (s) do traçado naquele horário (hora local), preferindo viagens de sábado."""
        faixas = [f for f in self.freq.get(shape_id, []) if f[1] <= segundos_do_dia < f[2]]
        faixas.sort(key=lambda f: not f[0])
        return faixas[0][3] if faixas else None

    def pontos_do_tracado(self, shape_id: str) -> list[tuple[int, str, str, float]]:
        """Pontos do traçado em ordem, com a distância ao longo dele: [(seq, stop_id, nome, dist)]."""
        if shape_id not in self._no_tracado:
            self._no_tracado[shape_id] = _pontos_no_tracado(self.seq.get(shape_id, []), self.pontos, self.tracados.get(shape_id))
        return self._no_tracado[shape_id]

    def linhas_do_ponto(self) -> dict[str, set[str]]:
        out: dict[str, set[str]] = collections.defaultdict(set)
        for shape_id, s in self.seq.items():
            servico = self.info.get(shape_id, ("",))[0]
            for _, sid in s:
                out[sid].add(servico)
        return out


def _pontos_no_tracado(seq, pontos, shp):
    if shp is None:
        return []
    out, prev = [], None
    for n, sid in sorted(seq):
        if sid not in pontos:
            continue
        _, la, lo = pontos[sid]
        px, py = xy(la, lo)
        dist, off = projeta(float(px), float(py), shp, prev, janela=(-50, 6000))
        if off > 80 or (prev is not None and dist <= prev):
            continue
        out.append((n, sid, pontos[sid][0], dist))
        prev = dist
    return out


def _ler(z, nome):
    with z.open(nome) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))


def carregar_gtfs(caminho: Path | str = GTFS_PADRAO, cache: Path | str | None = CACHE_PADRAO) -> Gtfs:
    caminho = Path(caminho)
    if cache and Path(cache).exists() and Path(cache).stat().st_mtime >= caminho.stat().st_mtime:
        with open(cache, "rb") as f:
            return pickle.load(f)
    z = zipfile.ZipFile(caminho)
    pontos = {r["stop_id"]: (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"])) for r in _ler(z, "stops.txt")}
    sabado = {c["service_id"] for c in _ler(z, "calendar.txt") if c.get("saturday") == "1"}
    trip_por_shape: dict[str, str] = {}
    info: dict[str, tuple] = {}
    viagem: dict[str, tuple[str, bool]] = {}
    for r in _ler(z, "trips.txt"):
        viagem[r["trip_id"]] = (r["shape_id"], r["service_id"] in sabado)
        # mesma escolha do gabarito da organização: a primeira viagem de cada traçado
        trip_por_shape.setdefault(r["shape_id"], r["trip_id"])
        info.setdefault(r["shape_id"], (r["trip_short_name"], r["route_id"], r["direction_id"], r["trip_headsign"]))
    alvo = {t: s for s, t in trip_por_shape.items()}
    seq: dict[str, list] = collections.defaultdict(list)
    for r in _ler(z, "stop_times.txt"):
        s = alvo.get(r["trip_id"])
        if s:
            seq[s].append((int(r["stop_sequence"]), r["stop_id"]))
    pts: dict[str, list] = collections.defaultdict(list)
    for r in _ler(z, "shapes.txt"):
        pts[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lat"]), float(r["shape_pt_lon"])))
    tracados = {}
    for s, p in pts.items():
        p.sort()
        a = np.array([(q[1], q[2]) for q in p])
        x, y = xy(a[:, 0], a[:, 1])
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        tracados[s] = (x, y, d)
    hms = lambda v: sum(int(x) * m for x, m in zip(v.split(":"), (3600, 60, 1)))  # noqa: E731
    freq: dict[str, list] = collections.defaultdict(list)
    for r in _ler(z, "frequencies.txt"):
        if r["trip_id"] in viagem:
            s, sab = viagem[r["trip_id"]]
            freq[s].append((sab, hms(r["start_time"]), hms(r["end_time"]), int(r["headway_secs"])))
    g = Gtfs(pontos=pontos, tracados=tracados, info=info, seq=dict(seq), freq=dict(freq))
    for s in g.seq:
        g.pontos_do_tracado(s)
    if cache:
        os.makedirs(Path(cache).parent, exist_ok=True)
        with open(cache, "wb") as f:
            pickle.dump(g, f)
    return g
