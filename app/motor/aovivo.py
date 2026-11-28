"""GPS ao vivo da SMTR (ou replay do dataset). CONTRATO usado pelo agente de atendimento e pela verificação.

    gps_agora() -> (registros por id_veiculo dos últimos GPS_JANELA_MIN minutos, instante de referência T)
    modo()      -> "aovivo" | "replay"   (variável GPS_MODO)

Ao vivo: uma thread de fundo consulta a API da SMTR (1 minuto por consulta, com paginação, abaixo de
5 req/s) a cada ~60 s e guarda só a janela recente em memória. Falha de rede não derruba nada: fica no log
e a próxima rodada tenta de novo. A thread começa no primeiro gps_agora() ou em start() (lifespan).

Replay: lê arquivos do dataset (padrão: os cinco exemplos de 21/11) e simula o relógio. T anda junto com o
relógio real a partir do início do arquivo (+ aquecimento) e volta ao começo quando o arquivo acaba.
Quem mostra T ao cidadão ou ao servidor deve dizer que o horário é simulado.

A limpeza é a mesma de app.motor.gps (relógio errado, sem posição, repetidos). Os registros devolvidos já
passam pela regra de corte em T (datetime < T e minuto_utc < T): quem usa pode (e deve) reaplicar
disponiveis(regs, ref) com o próprio ref.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import logging
import sys
import threading
import time
from pathlib import Path

import httpx

from app.config import get_settings
from app.motor.geo import ts
from app.motor.gps import Registro, disponiveis, ler_gps

log = logging.getLogger("aovivo")

URL = "https://its.mobilidade.rio/v1/geolocalizacao/veiculos"
RAIZ = Path(__file__).resolve().parents[2]
REPLAY_PADRAO = "data/builders-day-rio/mobilidade/exemplos/linha-*/gps.jsonl.gz"
PAUSA_PAGINA_S = 0.3       # bem abaixo de 5 req/s
MAX_PAGINAS = 40
TIMEOUT_S = 30
INTERVALO_S = 60


def _janela_s() -> int:
    return max(5, get_settings().gps_janela_min) * 60


def modo() -> str:
    """'aovivo' ou 'replay'."""
    return "replay" if get_settings().gps_modo.strip().lower() == "replay" else "aovivo"


# ---------------------------------------------------------------- limpeza (mesmas regras de app.motor.gps.ler_gps)

def limpar_minuto(minuto_utc: str, registros: list[dict], stats: collections.Counter | None = None) -> list[tuple[str, Registro]]:
    """Converte um minuto da API em (id_veiculo, Registro), descartando sem posição e relógio errado."""
    stats = stats if stats is not None else collections.Counter()
    m = ts(minuto_utc)
    out = []
    for r in registros:
        vid = r.get("id_veiculo")
        if not vid or r.get("latitude") is None or r.get("longitude") is None or not r.get("datetime"):
            stats["sem_posicao"] += 1
            continue
        try:
            t = ts(r["datetime"])
            reg = Registro(t, float(r["latitude"]), float(r["longitude"]), sys.intern(r.get("shape_id") or ""),
                           sys.intern(str(r.get("servico") or "")), float(r.get("velocidade") or 0), m)
        except (TypeError, ValueError):
            stats["invalido"] += 1
            continue
        if t < m - 600 or t > m + 120:   # relógio errado ou registro antigo reenviado
            stats["relogio_errado"] += 1
            continue
        out.append((sys.intern(vid), reg))
    return out


class Buffer:
    """Janela recente em memória: id_veiculo -> {datetime: Registro} (um registro por veículo e datetime)."""

    def __init__(self, janela_s: int):
        self.janela_s = janela_s
        self._dados: dict[str, dict[float, Registro]] = {}
        self._lock = threading.Lock()
        self.minutos: set[float] = set()

    def adicionar(self, minuto_utc: str, itens: list[tuple[str, Registro]], stats: collections.Counter) -> None:
        with self._lock:
            for vid, reg in itens:
                regs = self._dados.setdefault(vid, {})
                if reg.t in regs:
                    stats["repetidos"] += 1
                    continue
                regs[reg.t] = reg

    def podar(self, agora: float) -> None:
        corte = agora - self.janela_s
        with self._lock:
            for vid in list(self._dados):
                regs = {t: r for t, r in self._dados[vid].items() if t >= corte}
                if regs:
                    self._dados[vid] = regs
                else:
                    del self._dados[vid]
            self.minutos = {m for m in self.minutos if m >= corte - 60}

    def instantaneo(self, T: float) -> dict[str, list[Registro]]:
        corte = T - self.janela_s
        with self._lock:
            itens = [(vid, list(regs.values())) for vid, regs in self._dados.items()]
        out = {}
        for vid, regs in itens:
            regs = sorted(r for r in disponiveis(regs, T) if r.t >= corte)
            if regs:
                out[vid] = regs
        return out


# ---------------------------------------------------------------- ao vivo

def baixar_minuto(cliente: httpx.Client, minuto_utc: str) -> tuple[list[dict], list[str]]:
    """Um minuto da API com paginação (mesmos parâmetros de scripts/baixar_gps.py da organização)."""
    registros, cursor, pendentes = [], None, set()
    for _ in range(MAX_PAGINAS):
        params = {"minuto_utc": minuto_utc, "limit": 5000}
        if cursor:
            params["cursor"] = cursor
        for tentativa in range(2):      # a API devolve 500 de vez em quando: uma nova tentativa rápida
            r = cliente.get(URL, params=params)
            if r.status_code < 500 or tentativa:
                break
            time.sleep(1)
        r.raise_for_status()
        j = r.json()
        registros += j.get("data") or []
        pendentes |= {k for k, v in (j.get("providers_status") or {}).items() if v != "ok"}
        cursor = j.get("next_cursor")
        if not cursor:
            break
        time.sleep(PAUSA_PAGINA_S)
    return registros, sorted(pendentes)


def _minuto_str(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class AoVivo:
    def __init__(self):
        self.buffer = Buffer(_janela_s())
        self.stats: collections.Counter = collections.Counter()
        self.ultima_atualizacao: float | None = None
        self.ultimo_erro: str | None = None
        self._thread: threading.Thread | None = None
        self._parar = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, name="gps-aovivo", daemon=True)
        self._thread.start()

    def _rodada(self, cliente: httpx.Client) -> None:
        agora = time.time()
        ultimo = (agora // 60) * 60 - 60    # último minuto já encerrado
        n = int(self.buffer.janela_s // 60)
        for k in range(n, 0, -1):            # do mais antigo ao mais novo; na primeira rodada preenche a janela
            m = ultimo - (k - 1) * 60
            if m in self.buffer.minutos or self._parar.is_set():
                continue
            minuto = _minuto_str(m)
            try:
                brutos, pendentes = baixar_minuto(cliente, minuto)
            except Exception as e:  # noqa: BLE001 falha silenciosa: a próxima rodada tenta de novo
                self.stats["falhas"] += 1
                self.ultimo_erro = f"{minuto}: {type(e).__name__}"
                log.warning("GPS ao vivo: falha ao baixar %s (%s)", minuto, type(e).__name__)
                continue
            self.buffer.adicionar(minuto, limpar_minuto(minuto, brutos, self.stats), self.stats)
            self.ultima_atualizacao = time.time()
            # minuto vazio ou recente demais pode estar incompleto no servidor: baixa de novo na próxima rodada
            # (repetidos são descartados pelo buffer)
            if brutos and time.time() - m >= 120:
                self.buffer.minutos.add(m)
            if pendentes:
                log.info("GPS ao vivo %s: %d registros; fornecedores incompletos: %s", minuto, len(brutos), ", ".join(pendentes))
        self.buffer.podar(time.time())

    def _loop(self) -> None:
        with httpx.Client(timeout=TIMEOUT_S, headers={"User-Agent": "olho-no-busao/1.0"}) as cliente:
            while not self._parar.is_set():
                try:
                    self._rodada(cliente)
                except Exception:  # noqa: BLE001 a thread nunca morre
                    log.exception("GPS ao vivo: erro inesperado na rodada")
                # acorda ~10 s depois da virada do minuto, quando o minuto anterior já fechou no servidor
                espera = INTERVALO_S - (time.time() % 60) + 10
                self._parar.wait(min(max(espera, 5), INTERVALO_S + 10))

    def agora(self) -> tuple[dict[str, list[Registro]], float]:
        self.start()
        T = time.time()
        return self.buffer.instantaneo(T), T


# ---------------------------------------------------------------- replay

class Replay:
    def __init__(self, arquivos: list[str], aquecimento_s: int):
        self.arquivos = arquivos
        self.aquecimento_s = aquecimento_s
        self.gps: dict[str, list[Registro]] = {}
        self.inicio = self.fim = 0.0
        self.t0_real = 0.0
        self._carregado = False
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self._carregado:
                return
            if not self.arquivos:
                log.warning("Replay do GPS: nenhum arquivo encontrado em GPS_REPLAY_ARQUIVOS")
            self.gps, stats = ler_gps(self.arquivos)
            ms = [r.m for regs in self.gps.values() for r in regs]
            self.inicio, self.fim = (min(ms), max(ms) + 60) if ms else (time.time(), time.time() + 1)
            self.t0_real = time.time()
            self._carregado = True
            log.info("Replay do GPS: %d veículos de %s (limpeza: %s)", len(self.gps), self.arquivos, dict(stats))

    def relogio(self, agora_real: float | None = None) -> float:
        """Instante simulado: início do arquivo + aquecimento + tempo real decorrido (em laço)."""
        self.start()
        dur = max(self.fim - self.inicio - self.aquecimento_s, 60)
        decorrido = ((agora_real or time.time()) - self.t0_real) % dur
        return self.inicio + self.aquecimento_s + decorrido

    def agora(self) -> tuple[dict[str, list[Registro]], float]:
        T = self.relogio()
        corte = T - _janela_s()
        out = {}
        for vid, regs in self.gps.items():
            sel = [r for r in disponiveis(regs, T) if r.t >= corte]
            if sel:
                out[vid] = sel
        return out, T


def _arquivos_replay() -> list[str]:
    padrao = get_settings().gps_replay_arquivos.strip() or REPLAY_PADRAO
    out = []
    for p in padrao.split(","):
        p = p.strip()
        out += sorted(glob.glob(p if Path(p).is_absolute() else str(RAIZ / p)))
    return out


_fonte: AoVivo | Replay | None = None
_fonte_lock = threading.Lock()


def _obter_fonte() -> AoVivo | Replay:
    global _fonte
    with _fonte_lock:
        if _fonte is None:
            _fonte = Replay(_arquivos_replay(), get_settings().gps_replay_aquecimento_min * 60) if modo() == "replay" else AoVivo()
        return _fonte


def start() -> None:
    """Começa a coleta (ao vivo) ou carrega o arquivo (replay) em segundo plano. Não bloqueia; pode chamar várias vezes."""
    threading.Thread(target=lambda: _obter_fonte().start(), name="gps-start", daemon=True).start()


def gps_agora() -> tuple[dict[str, list[Registro]], float]:
    """(registros por id_veiculo dos últimos ~GPS_JANELA_MIN min, instante de referência T em epoch).

    Os registros já vêm limpos, ordenados e disponíveis em T (regra de corte); quem usa aplica
    disponiveis(regs, ref) com o próprio ref. Em modo replay, T é o relógio simulado (mostrar na
    tela/mensagem que é simulado). Ao vivo, logo depois de subir a janela ainda está enchendo.
    Nunca levanta exceção: em falha devolve ({}, agora).
    """
    try:
        return _obter_fonte().agora()
    except Exception:  # noqa: BLE001
        log.exception("GPS: falha ao montar o instantâneo")
        return {}, time.time()


def gps_fora(max_idade_s: int = 180) -> bool:
    """True se o GPS ao vivo da SMTR não atualiza há mais de 3 min (no replay nunca está fora)."""
    f = _obter_fonte()
    if isinstance(f, Replay):
        return False
    return f.ultima_atualizacao is None or time.time() - f.ultima_atualizacao > max_idade_s


def estado() -> dict:
    """Situação da fonte de GPS (para diagnóstico/saúde). Sem dados de cidadão."""
    f = _obter_fonte()
    if isinstance(f, Replay):
        return {"modo": "replay", "carregado": f._carregado, "arquivos": [Path(a).name for a in f.arquivos],
                "veiculos": len(f.gps), "relogio_simulado": _minuto_str(f.relogio()) if f._carregado else None}
    return {"modo": "aovivo", "ultima_atualizacao": _minuto_str(f.ultima_atualizacao) if f.ultima_atualizacao else None,
            "minutos_em_memoria": len(f.buffer.minutos), "falhas": f.stats["falhas"], "ultimo_erro": f.ultimo_erro}
