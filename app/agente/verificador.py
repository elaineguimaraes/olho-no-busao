"""Agente verificador: modelo de linguagem (MODELO_VERIFICADOR) que faz a triagem da denúncia.

É um modelo DIFERENTE do detector, que é por regras (regras-gps-v1). Ele lê só a evidência já calculada
pelas regras (nunca o GPS bruto) e devolve recomendação, confiança e justificativa curta.

Sem ANTHROPIC_API_KEY, ou se a chamada falhar ou vier fora do formato, a recomendação é derivada do
resultado do GPS e gravada com modelo_triagem="regra-fallback", para ninguém confundir com a IA.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Callable, Optional

from app.config import get_settings
from app.motor.regras import Achado

log = logging.getLogger("verificador")

MODELO_FALLBACK = "regra-fallback"
RECOMENDACOES = {"procedente", "improcedente", "inconclusiva"}

POLITICA = """Você faz a triagem de denúncias anônimas de ônibus do Rio para a fiscalização da SMTR.
Recebe a denúncia (tipo, linha, horário, relato curto) e o achado de um detector por regras sobre o GPS.
Política:
- Evento não é fato: o GPS é indício. Recomende, não decida.
- confirmada com evidência clara -> procedente. sem_evidencia com evidência clara -> improcedente.
- Dado sujo (buraco no GPS, sem traçado, poucos registros, relógio errado) -> inconclusiva, nunca improcedente.
- nao_verificavel (lotação, conduta, conservação) -> inconclusiva, explicando que o GPS não mede isso.
- Relato contraditório com a evidência baixa a confiança.
Responda SÓ um JSON: {"recomendacao": "procedente|improcedente|inconclusiva", "confianca": 0.0-1.0, "justificativa": "até 2 frases em português"}

Exemplo: achado confirmada 0.85 "passou a 38 km/h sem registro parado" -> {"recomendacao":"procedente","confianca":0.8,"justificativa":"O GPS mostra o ônibus cruzando o ponto em velocidade, sem parar."}
Exemplo: achado inconclusiva 0.35 "buraco de 90 s no GPS" -> {"recomendacao":"inconclusiva","confianca":0.35,"justificativa":"Há um buraco no GPS justo no ponto; não dá para afirmar se parou."}"""


@dataclass
class Triagem:
    recomendacao: str
    confianca: float
    justificativa: str
    modelo: str


def triagem_fallback(achado: Achado, motivo: str = "sem chave da IA") -> Triagem:
    """Recomendação derivada só do resultado do GPS (registrada como regra-fallback, não como IA)."""
    r = achado.resultado
    if r == "confirmada":
        return Triagem("procedente", round(achado.confianca, 2),
                       f"Derivada do GPS ({motivo}): o detector confirmou o relato.", MODELO_FALLBACK)
    if r == "sem_evidencia":
        return Triagem("improcedente", round(achado.confianca, 2),
                       f"Derivada do GPS ({motivo}): o GPS contradiz o relato.", MODELO_FALLBACK)
    if r == "nao_verificavel":
        return Triagem("inconclusiva", 0.5, f"Derivada do GPS ({motivo}): o GPS não mede este tipo de relato; "
                       "cabe ao servidor avaliar o relato.", MODELO_FALLBACK)
    return Triagem("inconclusiva", round(min(achado.confianca, 0.5), 2),
                   f"Derivada do GPS ({motivo}): dados insuficientes para confirmar ou descartar.", MODELO_FALLBACK)


def _mensagem(denuncia: dict, achado: Achado) -> str:
    entrada = {
        "denuncia": {k: denuncia.get(k) for k in ("tipo", "servico", "id_veiculo", "stop_name", "ocorrido_em")}
        | {"relato": (denuncia.get("descricao") or "")[:400]},
        "achado_gps": {"resultado": achado.resultado, "confianca": round(achado.confianca, 2),
                       "evidencia": achado.evidencia[:1200], "modelo_detector": achado.modelo},
    }
    return json.dumps(entrada, ensure_ascii=False)


def interpretar(texto: str, achado: Achado) -> Optional[tuple[str, float, str]]:
    """Extrai e valida o JSON da resposta. Aplica as travas da política. None se o formato não servir."""
    m = re.search(r"\{.*\}", texto or "", re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        rec = str(obj["recomendacao"]).strip().lower()
        conf = min(max(float(obj["confianca"]), 0.0), 1.0)
        just = " ".join(str(obj.get("justificativa") or "").split())[:400]
    except (ValueError, KeyError, TypeError):
        return None
    if rec not in RECOMENDACOES or not just:
        return None
    # travas da política: dado insuficiente nunca vira improcedente; o que o GPS não mede é inconclusivo
    if achado.resultado == "nao_verificavel" and rec != "inconclusiva":
        rec, just = "inconclusiva", just + " (Ajustado: o GPS não mede este tipo de relato.)"
    elif achado.resultado == "inconclusiva" and rec == "improcedente":
        rec, just = "inconclusiva", just + " (Ajustado: GPS inconclusivo não descarta a denúncia.)"
    return rec, round(conf, 2), just


def _chamar_claude(sistema: str, mensagem: str) -> str:
    import anthropic

    cfg = get_settings()
    cliente = anthropic.Anthropic(api_key=cfg.anthropic_api_key, timeout=30, max_retries=1)
    resp = cliente.messages.create(model=cfg.modelo_verificador, max_tokens=300, system=sistema,
                                   messages=[{"role": "user", "content": mensagem}])
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


def triar(denuncia: dict, achado: Achado, chamar: Callable[[str, str], str] | None = None) -> Triagem:
    """Triagem de uma denúncia. Nunca levanta exceção: em qualquer falha usa o fallback por regra.

    denuncia: dict com tipo, servico, id_veiculo, stop_name, ocorrido_em (ISO) e descricao (sem dado pessoal).
    chamar: função (sistema, mensagem) -> texto; nos testes, um falso. Padrão: Claude com MODELO_VERIFICADOR.
    """
    cfg = get_settings()
    if chamar is None:
        if not cfg.anthropic_api_key:
            return triagem_fallback(achado)
        chamar = _chamar_claude
    try:
        texto = chamar(POLITICA, _mensagem(denuncia, achado))
    except Exception as e:  # noqa: BLE001
        log.warning("Verificador: falha na chamada ao modelo (%s); usando fallback", type(e).__name__)
        return triagem_fallback(achado, "falha na IA")
    lido = interpretar(texto, achado)
    if lido is None:
        log.warning("Verificador: resposta fora do formato; usando fallback")
        return triagem_fallback(achado, "resposta da IA fora do formato")
    return Triagem(*lido, modelo=cfg.modelo_verificador)
