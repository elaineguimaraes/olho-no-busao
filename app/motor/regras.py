"""Detector por regras sobre o GPS (modelo "regras-gps-v1").

As mesmas funções servem para verificar uma denúncia e para detectar eventos sem denúncia.
Cada regra devolve um `Achado`: resultado, confiança (0 a 1) e evidência em português, legível
pelo servidor no portal e pelo agente verificador. Evento não é fato: é indício com evidência.

Regra de corte: quem chama passa `ref` (instante da verificação). Só entram registros
disponíveis em `ref` (datetime < ref e minuto_utc < ref), via app.motor.gps.disponiveis.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from app.motor.geo import dist_m, iso, projeta, xy
from app.motor.gps import Registro, disponiveis
from app.motor.gtfs import Gtfs

MODELO_DETECTOR = "regras-gps-v1"
RIO = ZoneInfo("America/Sao_Paulo")

RAIO_PONTO = 40          # m ao longo do traçado: "estava no ponto"
VEL_PAROU = 5.0          # km/h: abaixo disso conta como parado
GAP_MAX_PASSAGEM = 45    # s entre registros: acima disso não dá para dizer se parou
DESVIO_M = 250           # m fora de todos os traçados da linha
DESVIO_SEGUIDOS = 3      # registros seguidos fora
DESVIO_ANDOU_M = 500     # e andando: ônibus parado na garagem ou no terminal fora do traçado não é desvio
VEL_EXCESSO = 70.0       # km/h, medido entre registros


@dataclass
class Achado:
    resultado: str                       # confirmada | sem_evidencia | inconclusiva | nao_verificavel
    confianca: float
    evidencia: str
    dados: dict = field(default_factory=dict)
    modelo: str = MODELO_DETECTOR


@dataclass
class Passagem:
    t: float
    id_veiculo: str
    shape_id: str
    vel_kmh: float          # velocidade média no par de registros que cruzou o ponto
    gap_s: float            # intervalo entre esses dois registros
    parado_s: float         # tempo com o veículo a até RAIO_PONTO do ponto
    vel_min_kmh: float      # menor velocidade informada perto do ponto


def _hora_rio(t: float) -> str:
    return dt.datetime.fromtimestamp(t, RIO).strftime("%H:%M")


def _segundos_do_dia_rio(t: float) -> int:
    d = dt.datetime.fromtimestamp(t, RIO)
    return d.hour * 3600 + d.minute * 60 + d.second


def tracados_da_linha(gtfs: Gtfs, servico: str) -> list[str]:
    return [s for s, inf in gtfs.info.items() if inf[0] == servico and s in gtfs.tracados]


def _da_linha(gps: dict[str, list[Registro]], servico: str, ref: float, ini: float, fim: float, veiculo: str | None = None):
    out = {}
    for vid, regs in gps.items():
        if veiculo and vid != veiculo:
            continue
        disp = [r for r in disponiveis(regs, ref) if ini <= r.t <= fim and (veiculo or r.servico == servico)]
        if disp:
            out[vid] = disp
    return out


def veiculos_proximos(gtfs: Gtfs, gps, servico: str, lat: float, lon: float, quando: float, ref: float,
                      raio_m: float = 600, janela_s: float = 600) -> list[dict]:
    """Veículos da linha que passaram perto do local por volta do horário (identificação do ônibus)."""
    out = []
    for vid, regs in _da_linha(gps, servico, ref, quando - janela_s, quando + janela_s).items():
        d, r = min(((dist_m(r.lat, r.lon, lat, lon), r) for r in regs), key=lambda x: x[0])
        if d <= raio_m:
            out.append({"id_veiculo": vid, "distancia_m": round(d), "quando": iso(r.t), "diferenca_s": round(r.t - quando)})
    return sorted(out, key=lambda v: (v["distancia_m"] // 100, abs(v["diferenca_s"])))


def passagens(gtfs: Gtfs, gps, servico: str, stop_id: str, ini: float, fim: float, ref: float,
              veiculo: str | None = None) -> tuple[list[Passagem], dict]:
    """Passagens de veículos da linha pelo ponto entre ini e fim, pelo mesmo método do gabarito."""
    cobertura = {"veiculos": 0, "veiculos_sem_tracado": 0}
    out: list[Passagem] = []
    for vid, regs in _da_linha(gps, servico, ref, ini - 300, fim + 300, veiculo).items():
        cobertura["veiculos"] += 1
        if not any(r.shape_id in gtfs.tracados for r in regs):
            cobertura["veiculos_sem_tracado"] += 1
            continue
        por_shape: dict[str, list[Registro]] = {}
        for r in regs:
            por_shape.setdefault(r.shape_id, []).append(r)
        for s, rs in por_shape.items():
            alvo = next((p for p in gtfs.pontos_do_tracado(s) if p[1] == stop_id), None)
            if alvo is None:
                continue
            shp = gtfs.tracados[s]
            X, Y = xy([r.lat for r in rs], [r.lon for r in rs])
            proj, prev = [], None
            for k, r in enumerate(rs):
                d, off = projeta(float(X[k]), float(Y[k]), shp, prev)
                if off <= 60:
                    proj.append((r, d))
                    prev = d
            perto = [(r, d) for r, d in proj if abs(d - alvo[3]) <= RAIO_PONTO]
            for (r0, d0), (r1, d1) in zip(proj, proj[1:]):
                dt_, dd = r1.t - r0.t, d1 - d0
                if 0 < dt_ <= 120 and 0 < dd <= 2000 and d0 < alvo[3] <= d1:
                    t = r0.t + (alvo[3] - d0) / dd * dt_
                    if not ini <= t <= fim:
                        continue
                    viz = [(r, d) for r, d in perto if abs(r.t - t) <= 180]
                    parado = (max(r.t for r, _ in viz) - min(r.t for r, _ in viz)) if len(viz) > 1 else 0.0
                    vmin = min((r.velocidade for r, _ in viz), default=dd / dt_ * 3.6)
                    out.append(Passagem(t, vid, s, dd / dt_ * 3.6, dt_, parado, vmin))
    return sorted(out, key=lambda p: p.t), cobertura


# ---------------------------------------------------------------- regras por tipo

def regra_passou_direto(gtfs, gps, servico, stop_id, quando, ref, veiculo=None) -> Achado:
    ps, cob = passagens(gtfs, gps, servico, stop_id, quando - 600, quando + 300, ref, veiculo)
    nome = gtfs.pontos.get(stop_id, ("ponto",))[0]
    if not ps:
        return Achado("inconclusiva", 0.3, f"Nenhuma passagem da linha {servico} pelo ponto {nome} encontrada no GPS entre "
                      f"{_hora_rio(quando - 600)} e {_hora_rio(quando + 300)} ({cob['veiculos']} veículos da linha, "
                      f"{cob['veiculos_sem_tracado']} sem traçado).", {"cobertura": cob})
    p = min(ps, key=lambda p: abs(p.t - quando))
    base = f"Ônibus {p.id_veiculo} passou pelo ponto {nome} às {_hora_rio(p.t)}"
    dados = {"passagem": p.__dict__ | {"t": iso(p.t)}}
    if p.gap_s > GAP_MAX_PASSAGEM:
        return Achado("inconclusiva", 0.35, f"{base}, mas o GPS tem um buraco de {p.gap_s:.0f} s ali: não dá para dizer se parou.", dados)
    if p.parado_s >= 15 or p.vel_min_kmh <= VEL_PAROU:
        return Achado("sem_evidencia", 0.75, f"{base} e ficou {p.parado_s:.0f} s junto ao ponto (velocidade mínima "
                      f"{p.vel_min_kmh:.0f} km/h): o GPS indica que parou.", dados)
    conf = 0.85 if p.gap_s <= 20 else 0.65
    return Achado("confirmada", conf, f"{base} a {p.vel_kmh:.0f} km/h, sem registro parado a menos de {RAIO_PONTO} m "
                  f"(intervalo do GPS: {p.gap_s:.0f} s). O GPS indica que não parou.", dados)


def regra_intervalo(gtfs, gps, servico, stop_id, quando, ref) -> Achado:
    """Demora / não passou: maior espera no ponto até o horário relatado, comparada ao intervalo programado.

    A janela começa onde o GPS começa (no máximo 1 h antes): antes disso não há dado, e contar o vazio como
    espera inventaria um buraco (GPS ao vivo guarda só ~20 min; os arquivos começam às 10h).
    """
    nome = gtfs.pontos.get(stop_id, ("ponto",))[0]
    inicio_gps = min((r.t for regs in gps.values() for r in disponiveis(regs[:50], ref)), default=None)
    if inicio_gps is None or inicio_gps >= quando:
        return Achado("inconclusiva", 0.2, f"Sem registros de GPS disponíveis antes de {_hora_rio(quando)}: não dá para "
                      f"medir a espera da linha {servico} no ponto {nome}.", {"cobertura": {"veiculos": 0}})
    ini = max(quando - 3600, inicio_gps)
    ps, cob = passagens(gtfs, gps, servico, stop_id, ini, quando, ref)
    planejado = next((gtfs.intervalo_planejado(s, _segundos_do_dia_rio(quando)) for s in tracados_da_linha(gtfs, servico)
                      if gtfs.intervalo_planejado(s, _segundos_do_dia_rio(quando))), None)
    tempos = [ini] + [p.t for p in ps] + [quando]
    espera = max(b - a for a, b in zip(tempos, tempos[1:])) if len(tempos) > 1 else 3600
    ultima = f"última passagem às {_hora_rio(ps[-1].t)}" if ps else "nenhuma passagem na última hora"
    dados = {"passagens": [iso(p.t) for p in ps], "maior_espera_s": round(espera), "intervalo_planejado_s": planejado, "cobertura": cob}
    sem_tracado = cob["veiculos"] and cob["veiculos_sem_tracado"] / cob["veiculos"] > 0.5
    if planejado is None:
        return Achado("inconclusiva", 0.3, f"Linha {servico} no ponto {nome}: maior espera de {espera / 60:.0f} min ({ultima}), "
                      "mas não há intervalo programado no GTFS para comparar.", dados)
    if sem_tracado:
        return Achado("inconclusiva", 0.3, f"Mais da metade dos veículos da linha {servico} não informa o traçado: as passagens "
                      f"pelo ponto {nome} não podem ser contadas com segurança.", dados)
    txt = f"Linha {servico} no ponto {nome}: maior espera de {espera / 60:.0f} min ({ultima}); intervalo programado de {planejado / 60:.0f} min."
    limiar = max(2 * planejado, planejado + 600)
    if ini > quando - 3600:
        txt += f" GPS disponível desde {_hora_rio(ini)}."
        dados["gps_desde"] = iso(ini)
    if espera >= limiar:
        return Achado("confirmada", 0.8 if len(ps) >= 2 else 0.65, txt + " Espera bem acima do programado.", dados)
    if quando - ini < limiar:
        return Achado("inconclusiva", 0.35, txt + " Janela de GPS curta demais para descartar uma espera longa.", dados)
    if espera <= 1.2 * planejado:
        return Achado("sem_evidencia", 0.7, txt + " Espera dentro do programado.", dados)
    return Achado("inconclusiva", 0.5, txt + " Acima do programado, mas não o suficiente para confirmar.", dados)


def regra_desvio(gtfs, gps, servico, quando, ref, veiculo=None) -> Achado:
    shapes = tracados_da_linha(gtfs, servico)
    regs = _da_linha(gps, servico, ref, quando - 900, quando + 300, veiculo)
    if not shapes or not regs:
        return Achado("inconclusiva", 0.3, f"Sem traçado no GTFS ou sem registros de GPS da linha {servico} perto do horário.",
                      {"veiculos": len(regs)})
    piores = []
    for vid, rs in regs.items():
        X, Y = xy([r.lat for r in rs], [r.lon for r in rs])
        fora, seq, andou, max_off = 0, 0, 0.0, 0.0
        for k in range(len(rs)):
            off = min(projeta(float(X[k]), float(Y[k]), gtfs.tracados[s])[1] for s in shapes)
            if off > DESVIO_M:
                andou = andou + dist_m(rs[k - 1].lat, rs[k - 1].lon, rs[k].lat, rs[k].lon) if seq else 0.0
                seq += 1
                if andou >= DESVIO_ANDOU_M:
                    fora = max(fora, seq)
                    max_off = max(max_off, off)
            else:
                seq, andou = 0, 0.0
        piores.append((fora, max_off, vid))
    fora, max_off, vid = max(piores)
    dados = {"veiculo": vid, "registros_seguidos_fora": fora, "maior_afastamento_m": round(max_off)}
    if fora >= DESVIO_SEGUIDOS and not any(r.shape_id for r in regs[vid]):
        return Achado("inconclusiva", 0.45, f"Ônibus {vid} andou fora dos traçados da linha {servico} (até {max_off:.0f} m), mas sem "
                      "viagem informada no GPS: pode ser deslocamento para a garagem ou para o início da linha.", dados)
    if fora >= DESVIO_SEGUIDOS:
        return Achado("confirmada", 0.8, f"Ônibus {vid} da linha {servico} ficou {fora} registros seguidos a mais de {DESVIO_M} m de "
                      f"todos os traçados da linha (até {max_off:.0f} m).", dados)
    return Achado("sem_evidencia", 0.65, f"{len(regs)} veículos da linha {servico} conferidos: nenhum andou mais de "
                  f"{DESVIO_ANDOU_M} m fora do traçado (parado em garagem ou terminal não conta).", dados)


def regra_velocidade(gtfs, gps, servico, quando, ref, veiculo=None) -> Achado:
    regs = _da_linha(gps, servico, ref, quando - 900, quando + 300, veiculo)
    if not regs:
        return Achado("inconclusiva", 0.3, f"Sem registros de GPS da linha {servico} perto do horário.")
    pior = (0.0, "", 0.0)
    for vid, rs in regs.items():
        seguidos = 0
        for a, b in zip(rs, rs[1:]):
            if not 5 <= b.t - a.t <= 60:
                seguidos = 0
                continue
            v = dist_m(a.lat, a.lon, b.lat, b.lon) / (b.t - a.t) * 3.6
            seguidos = seguidos + 1 if v > VEL_EXCESSO else 0
            if seguidos >= 2 and v > pior[0]:
                pior = (v, vid, b.t)
    if pior[1]:
        return Achado("confirmada", 0.7, f"Ônibus {pior[1]} a {pior[0]:.0f} km/h às {_hora_rio(pior[2])}, em dois trechos seguidos "
                      f"acima de {VEL_EXCESSO:.0f} km/h.", {"veiculo": pior[1], "vel_kmh": round(pior[0])})
    return Achado("sem_evidencia", 0.55, f"{len(regs)} veículos da linha {servico} conferidos: nenhum acima de {VEL_EXCESSO:.0f} km/h "
                  "em dois trechos seguidos.")


NAO_GPS = {"lotacao", "conservacao", "conduta", "outro"}


def verificar(gtfs: Gtfs, gps, tipo: str, servico: str | None, quando: float, ref: float,
              stop_id: str | None = None, veiculo: str | None = None) -> Achado:
    """Ponto de entrada: escolhe a regra pelo tipo da denúncia."""
    if tipo in NAO_GPS:
        return Achado("nao_verificavel", 1.0, "Tipo de relato que o GPS não mede. Segue para o servidor sem selo do GPS.")
    if not servico:
        return Achado("inconclusiva", 0.2, "Relato sem linha informada: não dá para conferir no GPS.")
    if tipo == "passou_direto":
        if not stop_id:
            return Achado("inconclusiva", 0.2, "Relato sem ponto identificado.")
        return regra_passou_direto(gtfs, gps, servico, stop_id, quando, ref, veiculo)
    if tipo in ("demora", "nao_passou"):
        if not stop_id:
            return Achado("inconclusiva", 0.2, "Relato sem ponto identificado.")
        return regra_intervalo(gtfs, gps, servico, stop_id, quando, ref)
    if tipo == "desvio":
        return regra_desvio(gtfs, gps, servico, quando, ref, veiculo)
    if tipo == "velocidade":
        return regra_velocidade(gtfs, gps, servico, quando, ref, veiculo)
    return Achado("nao_verificavel", 1.0, "Tipo sem regra de GPS.")
