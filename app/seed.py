"""Denúncias de DEMONSTRAÇÃO para o portal (todas com demonstracao=True e selo na tela).

    .venv/Scripts/python -m app.seed            # cria ~150 se ainda não houver dados de demonstração
    .venv/Scripts/python -m app.seed --reset    # apaga só as de demonstração (e suas verificações e decisões) e recria

Linhas, pontos (stop_id, nome e coordenadas) vêm do GTFS oficial; números de ônibus vêm do GPS histórico das
linhas de exemplo (ou são gerados no mesmo formato, letra + 5 dígitos). Relatos, verificações e decisões são
inventados: a evidência começa com "[demonstração]", modelo_triagem="demonstracao" e operadores fictícios.
Nunca toca nas denúncias reais (demonstracao=False).
"""
import argparse
import csv
import gzip
import io
import json
import random
import sys
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlmodel import Session, delete, func, select

from app.models import (
    AcaoFiscalizacao, Canal, Decisao, DecisaoHumana, Denuncia, Recomendacao, ResultadoGPS, StatusDenuncia,
    StatusFiscalizacao, TipoDenuncia, Verificacao, novo_protocolo,
)
from app.servicos.tempo import FUSO_RIO, agora_utc_naive, iso_z

MOBILIDADE = Path(__file__).resolve().parent.parent / "data" / "builders-day-rio" / "mobilidade"
GTFS = MOBILIDADE / "referencias" / "gtfs_schedule.zip"
EXEMPLOS = MOBILIDADE / "exemplos"

# peso = quanto a linha aparece nas denúncias
LINHAS = {"483": 16, "629": 12, "557": 12, "867": 8, "863": 10, "371": 10, "006": 7,
          "474": 9, "415": 7, "232": 5, "350": 6}
TIPOS = {TipoDenuncia.passou_direto: 24, TipoDenuncia.demora: 22, TipoDenuncia.nao_passou: 11,
         TipoDenuncia.desvio: 6, TipoDenuncia.velocidade: 8, TipoDenuncia.lotacao: 12,
         TipoDenuncia.conservacao: 9, TipoDenuncia.conduta: 6, TipoDenuncia.outro: 2}
GPS_MEDE = {TipoDenuncia.passou_direto, TipoDenuncia.demora, TipoDenuncia.nao_passou,
            TipoDenuncia.desvio, TipoDenuncia.velocidade}
# chance de o cidadão informar o número do ônibus
INFORMA_VEICULO = {TipoDenuncia.nao_passou: 0.0, TipoDenuncia.demora: 0.3}
OPERADORES = ["Servidor Demo", "Servidora Demo (SMTR)", "Fiscal Demo (SMTR)"]
RELATOS = {
    TipoDenuncia.passou_direto: ["O ônibus passou direto no ponto {p}, eu estava dando sinal.",
                                 "Motorista não parou no ponto {p} mesmo com gente esperando.",
                                 "Fiz sinal no {p} e o ônibus seguiu sem parar."],
    TipoDenuncia.demora: ["Esperando há mais de 40 minutos no ponto {p}.",
                          "Intervalo muito longo, já passaram três de outras linhas no {p}.",
                          "Mais de uma hora sem ônibus no ponto {p}."],
    TipoDenuncia.nao_passou: ["A linha não apareceu no ponto {p} o horário todo.",
                              "Nenhum ônibus da linha passou no {p} hoje cedo."],
    TipoDenuncia.desvio: ["O ônibus mudou o caminho e não passou pelo {p}.",
                          "Saiu do itinerário perto do {p}, sem aviso."],
    TipoDenuncia.velocidade: ["Motorista em alta velocidade perto do {p}, freadas bruscas.",
                              "Direção perigosa, cortando carros na altura do {p}."],
    TipoDenuncia.lotacao: ["Ônibus lotado, não deu para entrar no {p}.",
                           "Superlotado, gente pendurada na porta saindo do {p}."],
    TipoDenuncia.conservacao: ["Ar-condicionado desligado e janelas que não abrem.",
                               "Banco quebrado e goteira dentro do ônibus.",
                               "Ônibus muito sujo e com cheiro forte."],
    TipoDenuncia.conduta: ["Motorista grosseiro com passageiros idosos no {p}.",
                           "Cobrador se recusou a dar troco."],
    TipoDenuncia.outro: ["Letreiro apagado, difícil saber a linha no {p}."],
}


@dataclass
class Ponto:
    stop_id: str
    stop_name: str
    lat: float
    lon: float


def _ler_csv(z: zipfile.ZipFile, nome: str):
    return csv.DictReader(io.TextIOWrapper(z.open(nome), encoding="utf-8-sig"))


def carregar_pontos(linhas: list[str]) -> dict[str, list[Ponto]]:
    """Pontos reais de uma viagem por sentido de cada linha (GTFS: routes, trips, stop_times, stops)."""
    if not GTFS.exists():
        sys.exit(f"GTFS não encontrado em {GTFS}. Copie o dataset oficial para data/builders-day-rio/.")
    with zipfile.ZipFile(GTFS) as z:
        rota_linha = {r["route_id"]: r["route_short_name"] for r in _ler_csv(z, "routes.txt")
                      if r["route_short_name"] in linhas}
        viagens: dict[tuple[str, str], str] = {}
        for t in _ler_csv(z, "trips.txt"):
            if t["route_id"] in rota_linha:
                viagens.setdefault((rota_linha[t["route_id"]], t["direction_id"]), t["trip_id"])
        viagem_linha = {trip: linha for (linha, _), trip in viagens.items()}
        paradas: dict[str, set[str]] = {}
        for linha in io.TextIOWrapper(z.open("stop_times.txt"), encoding="utf-8-sig"):
            trip, _, resto = linha.partition(",")
            if trip in viagem_linha:
                stop_id = resto.split(",", 2)[1]
                paradas.setdefault(viagem_linha[trip], set()).add(stop_id)
        todos = set().union(*paradas.values()) if paradas else set()
        info = {s["stop_id"]: Ponto(s["stop_id"], s["stop_name"], float(s["stop_lat"]), float(s["stop_lon"]))
                for s in _ler_csv(z, "stops.txt") if s["stop_id"] in todos}
    return {l: sorted((info[s] for s in ids if s in info), key=lambda p: p.stop_id) for l, ids in paradas.items()}


def carregar_veiculos(linhas: list[str], rng: random.Random) -> dict[str, list[str]]:
    """Números de ordem reais do GPS histórico das linhas de exemplo; para as outras, gerados no mesmo formato."""
    veiculos: dict[str, set[str]] = {}
    for linha in linhas:
        arq = EXEMPLOS / f"linha-{linha}" / "gps.jsonl.gz"
        if not arq.exists():
            continue
        with gzip.open(arq, "rt", encoding="utf-8") as f:
            for i, txt in enumerate(f):
                for r in json.loads(txt).get("registros", []):
                    if r.get("servico") == linha and r.get("id_veiculo"):
                        veiculos.setdefault(linha, set()).add(r["id_veiculo"])
                if i > 120:  # duas horas de registros bastam para ter a frota da linha
                    break
    saida = {}
    for linha in linhas:
        if veiculos.get(linha):
            saida[linha] = sorted(veiculos[linha])[:20]
        else:
            letra = rng.choice("ABCD")
            base = rng.randint(10, 89) * 1000
            saida[linha] = [f"{letra}{base + rng.randint(0, 999):05d}" for _ in range(8)]
    return saida


def _sortear_horario(rng: random.Random, agora_rio: datetime) -> datetime:
    """Instante nos últimos 7 dias, com picos das 6h às 9h e das 17h às 20h no horário do Rio. Devolve UTC sem fuso."""
    pesos = [1, 0.5, 0.3, 0.3, 0.6, 2, 9, 11, 10, 5, 3, 3, 3.5, 3, 3, 3.5, 5, 9, 11, 10, 6, 3, 2, 1.5]
    while True:
        dia = agora_rio.date() - timedelta(days=rng.randint(0, 6))
        hora = rng.choices(range(24), weights=pesos)[0]
        local = datetime(dia.year, dia.month, dia.day, hora, rng.randint(0, 59), rng.randint(0, 59), tzinfo=FUSO_RIO)
        if local < agora_rio - timedelta(minutes=20):
            return local.astimezone(timezone.utc).replace(tzinfo=None)


def _verificacao(rng: random.Random, den: Denuncia, veiculos: list[str]) -> Verificacao:
    hora = iso_z(den.ocorrido_em)[11:19]
    v = den.id_veiculo or rng.choice(veiculos)
    if den.tipo in GPS_MEDE:
        resultado = rng.choices([ResultadoGPS.confirmada, ResultadoGPS.sem_evidencia, ResultadoGPS.inconclusiva],
                                weights=[52, 20, 28] if den.id_veiculo else [40, 25, 35])[0]
    else:
        resultado = ResultadoGPS.nao_verificavel
    textos = {
        ResultadoGPS.confirmada: {
            TipoDenuncia.passou_direto: f"{v} passou a {rng.randint(8, 30)} m do ponto às {hora}Z a "
                                        f"{rng.randint(25, 48)} km/h, sem registro abaixo de 5 km/h no minuto seguinte.",
            TipoDenuncia.demora: f"Intervalo de {rng.randint(32, 70)} min entre passagens da linha {den.servico} "
                                 f"no ponto; a mediana da última hora era {rng.randint(8, 15)} min.",
            TipoDenuncia.nao_passou: f"Nenhum veículo da linha {den.servico} a menos de 150 m do ponto entre "
                                     f"{rng.randint(45, 80)} min antes e o horário relatado.",
            TipoDenuncia.desvio: f"{v} a mais de {rng.randint(320, 900)} m do traçado por {rng.randint(4, 12)} min seguidos.",
            TipoDenuncia.velocidade: f"{v} registrou {rng.randint(72, 95)} km/h em via urbana perto do horário relatado.",
        },
        ResultadoGPS.sem_evidencia: f"Registros de GPS da linha {den.servico} não sustentam o relato: "
                                    f"{v} parou {rng.randint(15, 60)} s no ponto por volta de {hora}Z.",
        ResultadoGPS.inconclusiva: f"Poucos registros de GPS da linha {den.servico} na janela de "
                                   f"{hora}Z ({rng.randint(2, 4)} posições em 20 min); não dá para concluir.",
        ResultadoGPS.nao_verificavel: "O GPS não mede este tipo de ocorrência (lotação, conservação, conduta).",
    }
    t = textos[resultado]
    evidencia = t[den.tipo] if isinstance(t, dict) else t
    recomendacao = {
        ResultadoGPS.confirmada: rng.choices([Recomendacao.procedente, Recomendacao.inconclusiva], [9, 1])[0],
        ResultadoGPS.sem_evidencia: rng.choices([Recomendacao.improcedente, Recomendacao.inconclusiva], [8, 2])[0],
        ResultadoGPS.inconclusiva: Recomendacao.inconclusiva,
        ResultadoGPS.nao_verificavel: rng.choices([Recomendacao.inconclusiva, Recomendacao.procedente], [7, 3])[0],
    }[resultado]
    justificativa = {
        Recomendacao.procedente: "O relato é coerente com os dados disponíveis no horário informado.",
        Recomendacao.improcedente: "Os dados do GPS contradizem o relato no horário informado.",
        Recomendacao.inconclusiva: "Não há dados suficientes para recomendar; sugere-se acompanhar a linha.",
    }[recomendacao]
    return Verificacao(
        denuncia_id=den.id,
        criada_em=den.criada_em + timedelta(seconds=rng.randint(15, 90)),
        resultado_gps=resultado,
        evidencia=f"[demonstração] {evidencia}",
        modelo_detector="regras-gps-v1",
        confianca_detector=round(rng.uniform(0.35, 0.6) if resultado == ResultadoGPS.inconclusiva
                                 else rng.uniform(0.62, 0.93), 2),
        modelo_triagem="demonstracao",
        confianca_triagem=round(rng.uniform(0.55, 0.92), 2),
        recomendacao=recomendacao,
        justificativa=f"[demonstração] {justificativa}",
    )


def _decisao(rng: random.Random, den: Denuncia, verif: Verificacao, quando: datetime) -> Decisao:
    rec = verif.recomendacao
    humana = rng.choices([DecisaoHumana.aceitou, DecisaoHumana.rejeitou, DecisaoHumana.ajustou], [88, 6, 6])[0]
    observacao = ""
    if humana == DecisaoHumana.aceitou:
        final = {Recomendacao.procedente: StatusDenuncia.procedente,
                 Recomendacao.improcedente: StatusDenuncia.improcedente}.get(rec, StatusDenuncia.arquivada)
    elif humana == DecisaoHumana.rejeitou:
        final = StatusDenuncia.improcedente if rec == Recomendacao.procedente else StatusDenuncia.procedente
        observacao = "Discordo da recomendação após conferir o histórico da linha."
    else:
        final = rng.choice([StatusDenuncia.arquivada, StatusDenuncia.procedente, StatusDenuncia.improcedente])
        observacao = rng.choice(["Relato repetido de outra denúncia.", "Encaminhado à fiscalização de campo.",
                                 "Veículo estava em outra linha no horário."])
    return Decisao(denuncia_id=den.id, decisao_humana=humana, resultado_final=final,
                   operador=rng.choice(OPERADORES), observacao=observacao, decidido_em=quando)


OBS_FISCALIZACAO = {
    StatusFiscalizacao.pendente: [""],
    StatusFiscalizacao.em_campo: ["Notificação enviada ao consórcio.", "Equipe de campo designada para o ponto.",
                                  "Fiscal acompanhando a linha no horário relatado."],
    StatusFiscalizacao.concluida: ["Consórcio notificado; auto de infração lavrado.",
                                   "Consórcio notificado e respondeu com plano de correção.",
                                   "Motorista reorientado pela empresa após notificação."],
}


def _acao_fiscalizacao(rng: random.Random, den: Denuncia, dec: Decisao, agora: datetime) -> AcaoFiscalizacao:
    status = rng.choices(list(OBS_FISCALIZACAO), [45, 30, 25])[0]
    criada = dec.decidido_em
    atualizada = criada if status == StatusFiscalizacao.pendente else min(
        criada + timedelta(minutes=rng.randint(20, 900)), agora)
    return AcaoFiscalizacao(denuncia_id=den.id, status=status, criada_em=criada, atualizada_em=atualizada,
                            responsavel=dec.operador, observacao=rng.choice(OBS_FISCALIZACAO[status]))


def apagar_demonstracao(session: Session) -> int:
    ids = select(Denuncia.id).where(Denuncia.demonstracao == True)  # noqa: E712
    n = session.exec(select(func.count(Denuncia.id)).where(Denuncia.demonstracao == True)).one()  # noqa: E712
    session.exec(delete(AcaoFiscalizacao).where(AcaoFiscalizacao.denuncia_id.in_(ids)))
    session.exec(delete(Decisao).where(Decisao.denuncia_id.in_(ids)))
    session.exec(delete(Verificacao).where(Verificacao.denuncia_id.in_(ids)))
    session.exec(delete(Denuncia).where(Denuncia.demonstracao == True))  # noqa: E712
    session.commit()
    return n


def semear(session: Session, quantidade: int = 150, reset: bool = False, semente: int = 2811) -> int:
    """Cria as denúncias de demonstração. Idempotente: sem reset, não faz nada se já houver demonstração."""
    if reset:
        print(f"Apagadas {apagar_demonstracao(session)} denúncias de demonstração.")
    existentes = session.exec(select(func.count(Denuncia.id)).where(Denuncia.demonstracao == True)).one()  # noqa: E712
    if existentes:
        print(f"Já há {existentes} denúncias de demonstração. Use --reset para recriar.")
        return 0

    rng = random.Random(semente)
    linhas = list(LINHAS)
    pontos = {l: p for l, p in carregar_pontos(linhas).items() if p}
    linhas = [l for l in linhas if l in pontos]
    veiculos = carregar_veiculos(linhas, rng)
    agora = agora_utc_naive()
    agora_rio = agora.replace(tzinfo=timezone.utc).astimezone(FUSO_RIO)

    usados: set[str] = set(session.exec(select(Denuncia.protocolo)).all())
    denuncias = []
    for _ in range(quantidade):
        linha = rng.choices(linhas, weights=[LINHAS[l] for l in linhas])[0]
        tipo = rng.choices(list(TIPOS), weights=list(TIPOS.values()))[0]
        ponto = rng.choice(pontos[linha])
        ocorrido = _sortear_horario(rng, agora_rio)
        atraso_max = min(45 * 60, (agora - ocorrido).total_seconds() - 60)
        criada = ocorrido + timedelta(seconds=rng.uniform(120, atraso_max))
        informa = rng.random() < INFORMA_VEICULO.get(tipo, 0.85)
        protocolo = novo_protocolo()
        while protocolo in usados:
            protocolo = novo_protocolo()
        usados.add(protocolo)
        denuncias.append(Denuncia(
            protocolo=protocolo, criada_em=criada, ocorrido_em=ocorrido,
            canal=rng.choices([Canal.whatsapp, Canal.web], [85, 15])[0], tipo=tipo,
            descricao=rng.choice(RELATOS[tipo]).format(p=ponto.stop_name),
            servico=linha, id_veiculo=rng.choice(veiculos[linha]) if informa else None,
            latitude=ponto.lat, longitude=ponto.lon, stop_id=ponto.stop_id, stop_name=ponto.stop_name,
            status=StatusDenuncia.recebida, demonstracao=True,
        ))
    session.add_all(denuncias)
    session.flush()

    # as mais antigas já foram verificadas (~70%) e boa parte decidida (~40% do total); as recentes ainda estão na fila
    denuncias.sort(key=lambda d: d.criada_em)
    n_verif = round(quantidade * 0.70)
    n_decid = round(quantidade * 0.40)
    verificadas = denuncias[:n_verif]
    candidatas = verificadas[: min(n_verif, round(n_decid * 1.25))]
    decididas = {d.id for d in rng.sample(candidatas, min(n_decid, len(candidatas)))}

    for i, den in enumerate(denuncias[n_verif:]):
        den.status = StatusDenuncia.verificando if i >= len(denuncias) - n_verif - 3 else StatusDenuncia.recebida
    for den in verificadas:
        verif = _verificacao(rng, den, veiculos[den.servico])
        session.add(verif)
        den.status = StatusDenuncia.aguardando_decisao
        if den.id in decididas:
            quando = min(verif.criada_em + timedelta(minutes=rng.randint(10, 600)), agora - timedelta(seconds=30))
            dec = _decisao(rng, den, verif, quando)
            session.add(dec)
            if rng.random() < 0.06:  # revisão: uma segunda decisão, a primeira fica na trilha de auditoria
                quando2 = min(quando + timedelta(minutes=rng.randint(5, 120)), agora)
                dec = Decisao(denuncia_id=den.id, decisao_humana=DecisaoHumana.ajustou,
                              resultado_final=rng.choice([StatusDenuncia.arquivada, StatusDenuncia.procedente]),
                              operador=rng.choice(OPERADORES), observacao="Revisão após nova checagem da equipe.",
                              decidido_em=quando2)
                session.add(dec)
            den.status = dec.resultado_final
            if den.status == StatusDenuncia.procedente:
                session.add(_acao_fiscalizacao(rng, den, dec, agora))
    session.add_all(denuncias)
    session.commit()
    return quantidade


def main() -> None:
    from app.db import engine, init_db

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Cria denúncias de demonstração (demonstracao=True).")
    p.add_argument("--reset", action="store_true", help="apaga só as denúncias de demonstração antes de criar")
    p.add_argument("--quantidade", type=int, default=150)
    args = p.parse_args()
    inicio = time.perf_counter()
    init_db()
    with Session(engine) as session:
        n = semear(session, args.quantidade, args.reset)
    if n:
        print(f"Criadas {n} denúncias de demonstração em {time.perf_counter() - inicio:.1f} s.")


if __name__ == "__main__":
    main()
