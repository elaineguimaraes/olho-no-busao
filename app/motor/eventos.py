"""Detector proativo de eventos sobre um conjunto de GPS (modelo "regras-gps-v1", o mesmo das denúncias).

Eventos (candidatos, nunca fatos; cada um com evidência e confiança):
- buraco: intervalo entre duas passagens consecutivas da linha (mesmo traçado) num ponto maior ou igual a
  max(2 x programado, programado + 10 min) — o mesmo limiar de regras.regra_intervalo;
- comboio: dois ônibus da mesma linha e sentido (mesmo traçado) a menos de 2 min um do outro no mesmo
  ponto, em pelo menos 3 pontos (fora dos 2 primeiros, onde a fila do terminal é normal);
- desvio: regras.regra_desvio, a mesma regra que verifica denúncia de desvio.

Passagens: mesma projeção e mesmo critério de cruzamento de regras.passagens (registros consecutivos a
até 120 s e 2 km, afastamento do traçado até 60 m), calculados uma vez por traçado para todos os pontos.
Cruzamentos com buraco no GPS (intervalo > 120 s) não viram passagem, mas quebram o intervalo: um ônibus
que passou sem ser bem visto não pode fabricar um "buraco".

REGRA DE CORTE: cada passagem guarda `disponivel_em` = maior datetime e minuto_utc dos dois registros usados.
O evento é detectado no primeiro minuto cheio T > disponivel_em de todas as passagens que o sustentam, ou
seja, como se o detector rodasse a cada minuto só com registros datetime < T e minuto_utc < T. A projeção é
causal (só usa registros anteriores), então calcular uma vez equivale a recalcular em cada T. O desvio roda
em instantes T explícitos com ref=T.
"""
from __future__ import annotations

import bisect
import collections
from dataclasses import dataclass
from typing import Iterable

from app.motor.geo import iso, projeta, xy
from app.motor.gps import Registro
from app.motor.gtfs import Gtfs
from app.motor.regras import DESVIO_M, MODELO_DETECTOR, _segundos_do_dia_rio, regra_desvio

COMBOIO_S = 120
COMBOIO_MIN_PONTOS = 3
COMBOIO_PULA_PONTOS = 2
DESVIO_EVENTO_M = 500         # evento proativo de desvio só com afastamento máximo a partir daqui
DESVIO_LONGE_M = 5000         # acima disso a confiança cai (provável linha errada no GPS)
INTERVALO_MIN_COMBOIO = 360   # linha com ônibus programado a cada < 6 min: 2 min de distância é normal


@dataclass
class Cruzamento:
    t: float
    id_veiculo: str
    stop_id: str
    idx: int                  # posição do ponto no traçado (0 = primeiro)
    disponivel_em: float
    incerto: bool             # cruzou, mas com buraco no GPS


@dataclass
class Evento:
    detectado_em: float
    tipo: str                 # buraco | comboio | desvio
    servico: str
    id_veiculo: str
    stop_id: str
    descricao: str
    evidencia: str
    confianca: float
    modelo: str = MODELO_DETECTOR

    def linha_csv(self, id_evento: str) -> list[str]:
        return [id_evento, iso(self.detectado_em), self.tipo, self.servico, self.id_veiculo, self.stop_id,
                self.descricao, self.evidencia, f"{self.confianca:.2f}", self.modelo]


def _hz(t: float) -> str:
    """Hora no texto da evidência, no horário do Rio (é o que o servidor lê na tela): "10:37:10 (Rio)"."""
    import datetime as _dt
    return _dt.datetime.fromtimestamp(t, _dt.timezone(_dt.timedelta(hours=-3))).strftime("%H:%M:%S") + " (Rio)"


def _minuto_seguinte(t: float) -> float:
    return (t // 60) * 60 + 60


def cruzamentos_do_tracado(gtfs: Gtfs, shape: str, trilhas: dict[str, list[Registro]]) -> list[Cruzamento]:
    pontos = gtfs.pontos_do_tracado(shape)
    shp = gtfs.tracados.get(shape)
    if not pontos or shp is None:
        return []
    dists = [p[3] for p in pontos]
    ordem = sorted(range(len(pontos)), key=lambda i: dists[i])
    dist_ord = [dists[i] for i in ordem]
    out = []
    for vid, rs in trilhas.items():
        if len(rs) < 2:
            continue
        X, Y = xy([r.lat for r in rs], [r.lon for r in rs])
        proj, prev = [], None
        for k, r in enumerate(rs):
            d, off = projeta(float(X[k]), float(Y[k]), shp, prev)
            if off <= 60:
                proj.append((r, d))
                prev = d
        for (r0, d0), (r1, d1) in zip(proj, proj[1:]):
            dt_, dd = r1.t - r0.t, d1 - d0
            if dd <= 0 or dt_ <= 0 or dt_ > 1800:
                continue
            certo = dt_ <= 120 and dd <= 2000
            disp = max(r0.t, r0.m, r1.t, r1.m)
            a, b = bisect.bisect_right(dist_ord, d0), bisect.bisect_right(dist_ord, d1)
            for j in range(a, b):                    # pontos com d0 < dist <= d1
                i = ordem[j]
                t = r0.t + (dists[i] - d0) / dd * dt_
                out.append(Cruzamento(t, vid, pontos[i][1], i, disp, not certo))
    return out


def _por_ponto(cruz: list[Cruzamento]) -> dict[str, list[Cruzamento]]:
    g: dict[str, list[Cruzamento]] = collections.defaultdict(list)
    for c in cruz:
        g[c.stop_id].append(c)
    for v in g.values():
        v.sort(key=lambda c: c.t)
    return g


def _planejado(gtfs: Gtfs, shapes: list[str], t: float) -> int | None:
    """Menor intervalo programado entre os traçados do grupo (conservador: limiar mais alto)."""
    ps = [p for p in (gtfs.intervalo_planejado(s, _segundos_do_dia_rio(t)) for s in shapes) if p]
    return min(ps) if ps else None


def detectar_buracos(gtfs: Gtfs, shapes: list[str], cruz: list[Cruzamento], fonte: str, sem_tracado: float = 0.0) -> list[Evento]:
    """Buracos num grupo de traçados da mesma linha e sentido (variantes contam juntas: passou qualquer uma, não é buraco)."""
    servico, _, _, destino = gtfs.info.get(shapes[0], ("", "", "", ""))
    melhores: dict[tuple, Evento] = {}
    for stop, cs in _por_ponto(cruz).items():
        for a, b in zip(cs, cs[1:]):
            if a.incerto or b.incerto or a.id_veiculo == b.id_veiculo:
                continue
            plan = _planejado(gtfs, shapes, b.t)
            if not plan:
                continue
            gap = b.t - a.t
            if gap < max(2 * plan, plan + 600):
                continue
            det = _minuto_seguinte(max(a.disponivel_em, b.disponivel_em))
            chave = b.id_veiculo   # o mesmo buraco se propaga (e o da frente pode mudar por ultrapassagem)
            if chave in melhores and melhores[chave].detectado_em <= det:
                continue                      # fica a primeira detecção
            nome = gtfs.pontos.get(stop, ("ponto",))[0]
            conf = 0.6 + (0.1 if gap >= 3 * plan else 0.0) - 0.3 * sem_tracado
            melhores[chave] = Evento(
                det, "buraco", servico, "", stop,
                f"Intervalo de {gap / 60:.0f} min no ponto {nome}, sentido {destino}. O programado é {plan / 60:.0f} min.",
                f"{fonte}: passagens de {a.id_veiculo} às {_hz(a.t)} e de {b.id_veiculo} às {_hz(b.t)} neste ponto "
                f"(traçados {', '.join(shapes)}); nenhum outro veículo da linha nesse sentido cruzou o ponto entre as duas"
                + (f"; {sem_tracado:.0%} dos veículos da linha sem traçado no GPS" if sem_tracado else ""),
                round(min(max(conf, 0.3), 0.9), 2))
    return list(melhores.values())


def detectar_comboios(gtfs: Gtfs, shape: str, cruz: list[Cruzamento], fonte: str) -> list[Evento]:
    servico, _, _, destino = gtfs.info.get(shape, ("", "", "", ""))
    juntos: dict[tuple, list] = collections.defaultdict(list)
    for stop, cs in _por_ponto([c for c in cruz if not c.incerto and c.idx >= COMBOIO_PULA_PONTOS]).items():
        for a, b in zip(cs, cs[1:]):
            if a.id_veiculo != b.id_veiculo and b.t - a.t < COMBOIO_S:
                juntos[tuple(sorted((a.id_veiculo, b.id_veiculo)))].append((max(a.disponivel_em, b.disponivel_em), a, b))
    out = []
    for par, lista in juntos.items():
        if len(lista) < COMBOIO_MIN_PONTOS:
            continue
        lista.sort(key=lambda x: x[0])
        disp, a, b = lista[COMBOIO_MIN_PONTOS - 1]       # detectável quando o 3º ponto junto fica disponível
        n = sum(1 for x in lista if x[0] <= disp)        # só o que já se sabia em T (regra de corte)
        plan = gtfs.intervalo_planejado(shape, _segundos_do_dia_rio(b.t))
        if plan is not None and plan < INTERVALO_MIN_COMBOIO:
            continue
        nome = gtfs.pontos.get(a.stop_id, ("ponto",))[0]
        conf = 0.6 + 0.05 * (n - COMBOIO_MIN_PONTOS) - (0.1 if plan is None else 0.0)
        txt_plan = f" O programado é um a cada {plan / 60:.0f} min." if plan else ""
        out.append(Evento(
            _minuto_seguinte(disp), "comboio", servico, a.id_veiculo, a.stop_id,
            f"Dois veículos da linha {servico} (sentido {destino}) com {b.t - a.t:.0f} s de diferença no ponto {nome}.{txt_plan}",
            f"{fonte}: {a.id_veiculo} às {_hz(a.t)} e {b.id_veiculo} às {_hz(b.t)} (traçado {shape}); juntos, a menos de "
            f"{COMBOIO_S} s, em {n} pontos até a detecção",
            round(min(max(conf, 0.3), 0.85), 2)))
    return out


def detectar_desvios(gtfs: Gtfs, gps: dict[str, list[Registro]], instantes: Iterable[float], fonte: str) -> list[Evento]:
    """regra_desvio por linha em cada instante T (janela T-20 min a T, ref=T: regra de corte)."""
    por_linha: dict[str, dict[str, list[Registro]]] = collections.defaultdict(dict)
    for vid, regs in gps.items():
        servicos = {r.servico for r in regs if r.servico}
        for s in servicos:
            por_linha[s][vid] = regs
    vistos, out = set(), []
    for T in sorted(instantes):
        for servico, sub in por_linha.items():
            a = regra_desvio(gtfs, sub, servico, T - 300, T)
            if a.resultado != "confirmada":
                continue
            vid = a.dados.get("veiculo", "")
            if (servico, vid) in vistos:
                continue
            vistos.add((servico, vid))
            seg = [r for r in sub.get(vid, []) if T - 1200 <= r.t < T and r.m < T]
            outras = {gtfs.info[r.shape_id][0] for r in seg if r.shape_id in gtfs.info} - {servico}
            if outras:      # GPS diz uma linha e o traçado é de outra: dado sujo, não desvio
                continue
            afast = a.dados.get("maior_afastamento_m", 0)
            if afast < DESVIO_EVENTO_M:   # pouco além do limiar: imprecisão do traçado ou rua paralela
                continue
            conf, nota = a.confianca, ""
            if afast > DESVIO_LONGE_M:
                conf, nota = 0.5, " Muito longe do itinerário: pode ser o veículo rodando em outra linha sem atualizar o GPS."
            janela = f" entre {_hz(seg[0].t)} e {_hz(seg[-1].t)}" if seg else ""
            out.append(Evento(
                T, "desvio", servico, vid, "",
                f"Veículo a mais de {DESVIO_M} m de todos os traçados da linha {servico} por "
                f"{a.dados['registros_seguidos_fora']} registros seguidos (até {afast} m), andando.{nota}",
                f"{fonte}: {len(seg)} registros de {vid}{janela}; {a.evidencia}", conf))
    return out


def sem_tracado_por_linha(gtfs: Gtfs, gps: dict[str, list[Registro]]) -> dict[str, float]:
    """Fração de ônibus da linha sem traçado válido no GPS recebido. Trava de qualidade: só suprime linhas
    (nunca cria evento). No eventos.csv histórico usa o dia todo; ao vivo, só a janela já recebida (< T)."""
    tot, sem = collections.Counter(), collections.Counter()
    for regs in gps.values():
        servico = next((r.servico for r in regs if r.servico), "")
        if not servico:
            continue
        tot[servico] += 1
        if not any(r.shape_id in gtfs.tracados for r in regs):
            sem[servico] += 1
    return {s: sem[s] / n for s, n in tot.items()}


def detectar(gtfs: Gtfs, gps: dict[str, list[Registro]], fonte: str, instantes_desvio: Iterable[float] = ()) -> list[Evento]:
    """Todos os eventos de um conjunto de GPS (já limpo por app.motor.gps.ler_gps)."""
    trilhas_por_shape: dict[str, dict[str, list[Registro]]] = collections.defaultdict(dict)
    for vid, regs in gps.items():
        g: dict[str, list[Registro]] = collections.defaultdict(list)
        for r in regs:
            if r.shape_id in gtfs.tracados:
                g[r.shape_id].append(r)
        for s, rs in g.items():
            trilhas_por_shape[s][vid] = rs
    sem = sem_tracado_por_linha(gtfs, gps)
    eventos: list[Evento] = []
    grupos: dict[tuple, dict[str, list[Cruzamento]]] = collections.defaultdict(dict)
    for shape, trilhas in trilhas_por_shape.items():
        servico, _, direcao, _ = gtfs.info.get(shape, ("", "", "", ""))
        if sem.get(servico, 0) > 0.5:      # mesma trava de regra_intervalo: passagens não contáveis com segurança
            continue
        cruz = cruzamentos_do_tracado(gtfs, shape, trilhas)
        grupos[(servico, direcao)][shape] = cruz
        eventos += detectar_comboios(gtfs, shape, cruz, fonte)
    for (servico, _), por_shape in grupos.items():
        todos = [c for cs in por_shape.values() for c in cs]
        eventos += detectar_buracos(gtfs, sorted(por_shape), todos, fonte, sem.get(servico, 0.0))
    eventos += detectar_desvios(gtfs, gps, instantes_desvio, fonte)
    return sorted(eventos, key=lambda e: (e.detectado_em, e.servico, e.tipo))


def limitar(eventos: list[Evento], por_linha_tipo: int) -> list[Evento]:
    """Volume razoável: até N eventos por linha e tipo, os de maior confiança (desempate: o mais cedo)."""
    g: dict[tuple, list[Evento]] = collections.defaultdict(list)
    for e in eventos:
        g[(e.servico, e.tipo)].append(e)
    out = []
    for lista in g.values():
        out += sorted(lista, key=lambda e: (-e.confianca, e.detectado_em))[:por_linha_tipo]
    return sorted(out, key=lambda e: (e.detectado_em, e.servico, e.tipo))
