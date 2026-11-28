"""Ferramentas do agente de atendimento (WhatsApp e chat web).

Cada ferramenta recebe só argumentos do modelo (nunca o wa_id nem outro dado do cidadão) e devolve
um dict pequeno, pronto para virar JSON no tool_result. `executar` nunca levanta exceção: erro vira
{"erro": "..."} e o modelo explica ao cidadão.

Regra de corte da SMTR: a previsão e a identificação do ônibus usam só registros de GPS disponíveis
no instante T (datetime < T e minuto_utc < T), via app.motor.gps.disponiveis.
"""
from __future__ import annotations

import datetime as dt
import difflib
import logging
import math
import re
import unicodedata
from typing import Any

from pydantic import ValidationError
from sqlmodel import Session

from app import db
from app.models import TIPOS_SO_GPS, TipoDenuncia
from app.motor import aovivo, regras
from app.motor import servico as motor
from app.motor.geo import KX, KY, iso
from app.motor.gps import disponiveis
from app.motor.previsao import IDADE_MAX
from app.schemas import DenunciaEntrada
from app.servicos import denuncias, verificacao
from app.servicos.tempo import FUSO_RIO, iso_z
from app.whatsapp.privacidade import mascarar_texto

logger = logging.getLogger(__name__)

RAIO_MAX_PONTO_M = 3000      # ponto mais perto que isso: fora da área atendida
MAX_PONTOS = 3
MAX_ONIBUS = 5
HORIZONTE_MIN = 90           # previsão além disso não ajuda quem está no ponto
AVISO_REPLAY = "Horário simulado: o GPS é um replay do dataset da SMTR, não o trânsito de agora."
TIPOS = [t.value for t in TipoDenuncia if t not in TIPOS_SO_GPS]  # comboio/buraco: só alertas do GPS

# ---------- caches por instância de GTFS ----------
_indice: dict[int, dict] = {}


def _g():
    return motor.gtfs()


def _idx(g) -> dict:
    """Índices derivados do GTFS (calculados uma vez): linhas por ponto e pontos por traçado."""
    chave = id(g)
    if chave not in _indice:
        linhas: dict[str, set[tuple[str, str]]] = {}
        for shape_id, seq in g.seq.items():
            servico, _, _, destino = g.info.get(shape_id, ("", "", "", ""))
            for _, sid in seq:
                linhas.setdefault(sid, set()).add((servico, destino))
        _indice.clear()
        _indice[chave] = {"linhas": linhas, "pontos_tracado": {}}
    return _indice[chave]


def _pontos_do_tracado(g, shape_id: str) -> set[str]:
    cache = _idx(g)["pontos_tracado"]
    if shape_id not in cache:
        cache[shape_id] = {p[1] for p in g.pontos_do_tracado(shape_id)}
    return cache[shape_id]


def _dist(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return math.hypot((lon2 - lon1) * KX, (lat2 - lat1) * KY)


def _hora_rio(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(FUSO_RIO).strftime("%H:%M")


def _coord(lat: Any, lon: Any) -> tuple[float, float]:
    la, lo = float(lat), float(lon)
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        raise ValueError("coordenadas inválidas")
    return la, lo


def _linhas(g, stop_id: str) -> list[dict]:
    pares = sorted(_idx(g)["linhas"].get(stop_id, set()))
    return [{"servico": s, "destino": d} for s, d in pares if s]


# ---------- ferramentas ----------

def ponto_mais_proximo(lat: float, lon: float) -> dict:
    la, lo = _coord(lat, lon)
    g = _g()
    perto = sorted((_dist(la, lo, p[1], p[2]), sid) for sid, p in g.pontos.items())[:MAX_PONTOS]
    pontos = [
        {"stop_id": sid, "nome": g.pontos[sid][0], "distancia_m": round(d),
         "linhas": sorted({x["servico"] for x in _linhas(g, sid)})}
        for d, sid in perto if d <= RAIO_MAX_PONTO_M
    ]
    if not pontos:
        return {"pontos": [], "mensagem": "Nenhum ponto de ônibus a menos de 3 km. Fora da área atendida?"}
    return {"pontos": pontos}


_PALAVRAS_VAZIAS = {
    "rua", "r", "av", "avenida", "estrada", "estr", "praca", "pca", "largo", "travessa", "tv", "ponto", "parada",
    "onibus", "perto", "frente", "esquina", "de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "no", "na",
    "nos", "nas", "em", "ao", "com", "bairro", "estou", "to", "aqui", "quase", "sentido", "indo", "para", "pra",
    # títulos comuns em nome de rua: sozinhos não distinguem ("General Glicério" não é "General Olímpio")
    "general", "marechal", "almirante", "presidente", "professor", "doutor", "dr", "padre", "ministro", "visconde",
    "barao", "conde", "conselheiro", "engenheiro", "senador", "deputado", "santa", "santo", "sao", "nossa", "senhora",
}
_SINONIMOS = {"xv": "quinze"}  # Praça XV = Praça Quinze de Novembro no GTFS
MIN_ACERTO = 0.5  # fração mínima das palavras do texto que aparecem no nome do ponto


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split())


def _nomes_normalizados(g) -> list[tuple[str, str, list[str]]]:
    """(stop_id, nome normalizado, palavras do nome), calculado uma vez por GTFS."""
    cache = _idx(g)
    if "nomes" not in cache:
        cache["nomes"] = [(sid, n, n.split()) for sid, p in g.pontos.items() if (n := _normalizar(p[0]))]
    return cache["nomes"]


def _pontos_da_linha(g, servico: str) -> list[str]:
    """stop_ids da linha (todos os sentidos), na ordem do trajeto, sem repetir."""
    sv = str(servico).strip().upper()
    vistos: dict[str, None] = {}
    for shape, info in g.info.items():
        if str(info[0]).upper() == sv:
            for _, sid in g.seq.get(shape, []):
                vistos.setdefault(sid, None)
    return list(vistos)


def buscar_ponto(texto: str, servico: str | None = None) -> dict:
    """Pontos cujo nome (stop_name do GTFS) mais se parece com o texto: nome do ponto, rua, referência.

    Com `servico`, procura só entre os pontos dessa linha. No GTFS os pontos costumam ter o nome da rua
    transversal ("Pires de Almeida"), não da rua por onde o ônibus passa; se nada bater, devolve a lista de
    pontos da linha para o modelo escolher o mais provável.
    """
    consulta = _normalizar(texto)[:100]
    palavras = [_SINONIMOS.get(p, p) for p in consulta.split() if p not in _PALAVRAS_VAZIAS] or consulta.split()
    if not palavras:
        return {"erro": "Escreva o nome do ponto, da rua ou de uma referência."}
    g = _g()
    da_linha = set(_pontos_da_linha(g, servico)) if servico else None
    if servico and not da_linha:
        return {"pontos": [], "mensagem": f"A linha {servico} não existe no GTFS. Confirme a linha com o cidadão."}
    achados = []
    for sid, nome, tokens in _nomes_normalizados(g):
        if da_linha is not None and sid not in da_linha:
            continue
        acertos = sum(1 for p in palavras if any(t.startswith(p) for t in tokens) or (len(p) > 3 and p in nome))
        fracao = acertos / len(palavras)
        if fracao >= MIN_ACERTO:
            achados.append((fracao, difflib.SequenceMatcher(None, consulta, nome).ratio(), sid))
    achados.sort(reverse=True)
    if achados and achados[0][0] == 1:  # tem ponto com todas as palavras: os parciais só confundem
        achados = [a for a in achados if a[0] == 1]
    pontos = []
    for _, _, sid in achados[:MAX_PONTOS]:
        nome, lat, lon = g.pontos[sid]
        pontos.append({"stop_id": sid, "nome": nome, "lat": round(float(lat), 6), "lon": round(float(lon), 6),
                       "linhas": sorted({x["servico"] for x in _linhas(g, sid)})})
    if not pontos and servico:
        nomes = [{"stop_id": sid, "nome": g.pontos[sid][0]} for sid in _pontos_da_linha(g, servico)][:80]
        return {"pontos": [], "pontos_da_linha": nomes,
                "mensagem": "Nenhum ponto da linha com esse nome. Os pontos têm nome de rua transversal: escolha o "
                            "mais provável pelo que o cidadão disse (rua, esquina, sentido) e confirme com ele."}
    if not pontos:
        return {"pontos": [], "mensagem": "Não achei ponto com esse nome. Peça outra referência (rua, esquina, ponto conhecido)."}
    return {"pontos": pontos}


def linhas_do_ponto(stop_id: str) -> dict:
    g = _g()
    sid = str(stop_id).strip()
    if sid not in g.pontos:
        return {"erro": f"Ponto {sid} não existe no GTFS."}
    return {"stop_id": sid, "nome": g.pontos[sid][0], "linhas": _linhas(g, sid)}


def prever_chegada(stop_id: str, servico: str | None = None) -> dict:
    g, prev = _g(), motor.previsor()
    sid = str(stop_id).strip()
    if sid not in g.pontos:
        return {"erro": f"Ponto {sid} não existe no GTFS."}
    servico = str(servico).strip() if servico else None
    gps, T = aovivo.gps_agora()
    onibus = []
    for vid, regs in gps.items():
        disp = disponiveis(regs, T)  # regra de corte: só o que já se sabia em T
        if not disp or T - disp[-1].t > IDADE_MAX:
            continue
        ult = disp[-1]
        if servico and ult.servico != servico:
            continue
        if sid not in _pontos_do_tracado(g, ult.shape_id):
            continue
        pos = prev.posicao(disp)
        if pos is None or prev.tempo_ate(pos, sid) is None:  # o ponto já ficou para trás
            continue
        eta = prev.prever_disp(disp, T, sid, pos)
        if eta is None:
            continue
        minutos = round((eta - T) / 60)
        if minutos > HORIZONTE_MIN:
            continue
        info = g.info.get(ult.shape_id, (ult.servico, "", "", ""))
        onibus.append({"servico": info[0] or ult.servico, "destino": info[3], "id_veiculo": vid,
                       "minutos": minutos, "chega_as": _hora_rio(eta)})
    onibus.sort(key=lambda o: o["minutos"])
    out: dict[str, Any] = {"stop_id": sid, "nome": g.pontos[sid][0], "referencia": iso(T),
                           "onibus": onibus[:MAX_ONIBUS]}
    if aovivo.modo() == "replay":
        out["aviso"] = AVISO_REPLAY
    elif not onibus and aovivo.gps_fora():
        out["aviso"] = AVISO_GPS_FORA_PREVISAO
    if not onibus:
        out["mensagem"] = "Sem ônibus no GPS agora vindo para esse ponto" + (f" na linha {servico}." if servico else ".")
    return out


def veiculos_proximos(servico: str, lat: float, lon: float, quando: str | None = None) -> dict:
    la, lo = _coord(lat, lon)
    gps, T = aovivo.gps_agora()
    instante = T
    if quando:
        instante = min(dt.datetime.fromisoformat(str(quando).replace("Z", "+00:00")).timestamp(), T)
    achados = regras.veiculos_proximos(_g(), gps, str(servico).strip(), la, lo, instante, T)[:MAX_ONIBUS]
    out: dict[str, Any] = {"servico": str(servico).strip(), "veiculos": achados}
    if aovivo.modo() == "replay":
        out["aviso"] = AVISO_REPLAY
    if not achados:
        out["mensagem"] = "Nenhum ônibus dessa linha no GPS perto desse local e horário."
    return out


RAIO_LINHA_M = 400   # linhas que param a até 400 m do local contam como "passa ali"


def linhas_no_local(stop_id: str | None, lat: float | None, lon: float | None) -> set[str] | None:
    """Linhas (servico) que param no ponto informado ou a até RAIO_LINHA_M do local. None se não dá para saber."""
    try:
        g = _g()
        if stop_id and str(stop_id).strip() in g.pontos:
            p = g.pontos[str(stop_id).strip()]
            lat, lon = p[1], p[2]
        if lat is None or lon is None:
            return None
        la, lo = _coord(lat, lon)
        perto = [sid for sid, p in g.pontos.items() if _dist(la, lo, p[1], p[2]) <= RAIO_LINHA_M]
        return {x["servico"] for sid in perto for x in _linhas(g, sid)} if perto else None
    except Exception:  # noqa: BLE001 sem GTFS a conferência não bloqueia o registro
        return None


def registrar_denuncia(tipo: str, servico: str, descricao: str = "", stop_id: str | None = None,
                       id_veiculo: str | None = None, ocorrido_em: str | None = None,
                       lat: float | None = None, lon: float | None = None, linha_confirmada: bool = False,
                       *, canal: str = "whatsapp") -> dict:
    if tipo not in TIPOS:
        return {"erro": f"Tipo inválido. Use um destes: {', '.join(TIPOS)}."}
    # Confere no GTFS se a linha passa onde o cidadão disse (desvio é justamente estar fora do trajeto).
    if tipo != "desvio" and not linha_confirmada:
        linhas = linhas_no_local(stop_id, lat, lon)
        sv = str(servico).strip().upper()
        if linhas is not None and sv not in {x.upper() for x in linhas}:
            return {"confirmar_linha": True, "registrada": False,
                    "mensagem": f"Pelo GTFS, a linha {servico} não passa nesse local. Peça ao cidadão para confirmar "
                                "a linha. Se ele confirmar mesmo assim, chame de novo com linha_confirmada=true.",
                    "linhas_que_passam_perto": sorted(linhas)[:15]}
    stop_name = None
    if stop_id:
        try:
            p = _g().pontos.get(str(stop_id).strip())
            stop_name = p[0] if p else None
            if p and (lat is None or lon is None):
                lat, lon = p[1], p[2]
        except Exception:  # GTFS indisponível não impede o registro
            logger.warning("GTFS indisponível ao registrar denúncia")
    try:
        dados = DenunciaEntrada(
            canal=canal, tipo=tipo, servico=str(servico), descricao=mascarar_texto(descricao or "")[:2000],
            id_veiculo=id_veiculo, ocorrido_em=ocorrido_em, latitude=lat, longitude=lon,
            stop_id=str(stop_id) if stop_id else None, stop_name=stop_name,
        )
    except ValidationError as e:
        campos = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        return {"erro": f"Dados inválidos ({campos})."}
    with Session(db.engine) as session:
        den = denuncias.criar_denuncia(session, dados)
        den_id, protocolo, status = den.id, den.protocolo, den.status.value
    verificacao.agendar_verificacao(den_id)
    logger.info("denúncia registrada pelo agente protocolo=%s tipo=%s canal=%s", protocolo, tipo, canal)
    out = {"protocolo": protocolo, "status": status}
    if aovivo.modo() != "replay" and aovivo.gps_fora():
        out["aviso"] = AVISO_GPS_FORA_DENUNCIA
    return out


AVISO_GPS_FORA_PREVISAO = "O GPS da SMTR está fora do ar agora: não consigo prever a chegada. Tente em alguns minutos."
AVISO_GPS_FORA_DENUNCIA = ("Denúncia registrada. O GPS da SMTR está fora do ar agora: a conferência pelo GPS "
                           "será feita automaticamente quando ele voltar.")

_PROTOCOLO_CIDADAO = re.compile(r"^FO-[A-Z0-9]{6}$")


def consultar_protocolo(protocolo: str) -> dict:
    """Só a situação da denúncia do próprio cidadão (protocolo exato FO-XXXXXX).

    Segurança: nunca devolve relato, linha, carro, local, evidência do GPS ou decisão do servidor. Quem
    tem o protocolo é quem registrou; mesmo assim, só a situação sai daqui (protocolo vazado não expõe nada).
    """
    p = str(protocolo or "").strip().upper()
    if not _PROTOCOLO_CIDADAO.match(p):
        return {"erro": "Protocolo inválido. O formato é FO-XXXXXX."}
    with Session(db.engine) as session:
        den = denuncias.buscar(session, p)
        if den is None or den.demonstracao or getattr(den.origem, "value", den.origem) != "cidadao":
            return {"erro": "Protocolo não encontrado."}
        return {"protocolo": den.protocolo, "status": getattr(den.status, "value", den.status)}


# ---------- definição para a API da Anthropic ----------

_NUM = {"type": "number"}
_TXT = {"type": "string"}

DEFINICOES: list[dict] = [
    {"name": "ponto_mais_proximo",
     "description": "Os 3 pontos de ônibus mais próximos de uma coordenada, com distância e linhas.",
     "input_schema": {"type": "object", "properties": {"lat": _NUM, "lon": _NUM}, "required": ["lat", "lon"]}},
    {"name": "buscar_ponto",
     "description": "Acha até 3 pontos de ônibus pelo nome: use quando o cidadão escrever o ponto, a rua, uma "
                    "referência ou o bairro em vez de mandar a localização. Devolve stop_id, nome, lat/lon e linhas; "
                    "siga com prever_chegada.",
     "input_schema": {"type": "object", "properties": {"texto": {"type": "string", "description":
                      "O que o cidadão escreveu sobre o lugar, ex.: 'Almirante Barroso', 'Praça XV'."},
                      "servico": {"type": "string", "description": "A linha, se o cidadão disse. Restringe aos pontos "
                                  "dessa linha (recomendado)."}},
                      "required": ["texto"]}},
    {"name": "linhas_do_ponto",
     "description": "Linhas (servico) e destinos que param num ponto (stop_id).",
     "input_schema": {"type": "object", "properties": {"stop_id": _TXT}, "required": ["stop_id"]}},
    {"name": "prever_chegada",
     "description": "Próximos ônibus chegando a um ponto, em minutos, pelo GPS da SMTR. servico opcional filtra a linha.",
     "input_schema": {"type": "object", "properties": {"stop_id": _TXT, "servico": _TXT}, "required": ["stop_id"]}},
    {"name": "veiculos_proximos",
     "description": "Ônibus de uma linha que passaram perto de um local (para identificar o número do carro). "
                    "quando: ISO 8601 com fuso; omitido = agora.",
     "input_schema": {"type": "object", "properties": {"servico": _TXT, "lat": _NUM, "lon": _NUM, "quando": _TXT},
                      "required": ["servico", "lat", "lon"]}},
    {"name": "registrar_denuncia",
     "description": "Registra a denúncia anônima e devolve o protocolo. SÓ chame depois de o cidadão confirmar o resumo.",
     "input_schema": {"type": "object", "properties": {
         "tipo": {"type": "string", "enum": TIPOS}, "servico": _TXT,
         "descricao": {"type": "string", "description": "Relato em poucas palavras, sem nome nem telefone."},
         "stop_id": _TXT, "id_veiculo": _TXT,
         "ocorrido_em": {"type": "string", "description": "ISO 8601 com fuso, ex.: 2026-11-28T13:50:00-03:00"},
         "lat": _NUM, "lon": _NUM,
         "linha_confirmada": {"type": "boolean", "description": "true só depois de o cidadão reconfirmar uma linha "
                              "que, pelo GTFS, não passa no local."}}, "required": ["tipo", "servico", "descricao"]}},
    {"name": "consultar_protocolo",
     "description": "Só a situação (status) da denúncia do próprio cidadão, pelo protocolo exato FO-XXXXXX. "
                    "Não devolve nenhum outro dado da denúncia.",
     "input_schema": {"type": "object", "properties": {"protocolo": _TXT}, "required": ["protocolo"]}},
]

_FUNCOES = {
    "ponto_mais_proximo": ponto_mais_proximo,
    "buscar_ponto": buscar_ponto,
    "linhas_do_ponto": linhas_do_ponto,
    "prever_chegada": prever_chegada,
    "veiculos_proximos": veiculos_proximos,
    "registrar_denuncia": registrar_denuncia,
    "consultar_protocolo": consultar_protocolo,
}


def executar(nome: str, args: dict | None, canal: str = "whatsapp") -> dict:
    """Roda a ferramenta pedida pelo modelo. Nunca levanta exceção."""
    funcao = _FUNCOES.get(nome)
    if funcao is None:
        return {"erro": f"Ferramenta desconhecida: {nome}."}
    args = dict(args or {})
    try:
        if nome == "registrar_denuncia":
            return funcao(**args, canal=canal)
        return funcao(**args)
    except FileNotFoundError:
        logger.error("dados do motor indisponíveis (GTFS) na ferramenta %s", nome)
        return {"erro": "Dados de linhas e pontos indisponíveis agora."}
    except (TypeError, ValueError) as e:
        return {"erro": f"Argumentos inválidos: {e}"}
    except Exception:
        logger.exception("falha na ferramenta %s", nome)
        return {"erro": "Falha interna ao consultar. Tente de novo."}
