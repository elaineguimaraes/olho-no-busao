#!/usr/bin/env python3
"""Confere o formato dos arquivos de entrega da Trilha Prefeitura do Rio.

Uso (a partir da raiz do projeto):
    python scripts/validar_entrega.py [--dir entregas]

Procura em --dir (padrão: raiz do projeto, depois entregas/):
    previsoes-caso-principal.csv, previsoes-caso-adicional.csv, eventos.csv, decisoes.csv

Não mede a precisão (para isso use avaliar_previsao.py nos exemplos). Só confere se a entrega
será lida corretamente: colunas, chaves, cobertura dos pedidos, formato UTC e campos obrigatórios.
Sai com código 1 se encontrar algum erro.
"""
import argparse, csv, datetime as dt, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOB = os.path.join(RAIZ, "data", "builders-day-rio", "mobilidade")
PEDIDOS = {
    "previsoes-caso-principal.csv": os.path.join(MOB, "caso-principal", "pedidos-de-previsao.csv"),
    "previsoes-caso-adicional.csv": os.path.join(MOB, "caso-adicional", "pedidos-de-previsao.csv"),
}
COLS_PREV = ["feita_em", "id_veiculo", "stop_id", "chegada_prevista"]
COLS_EV = ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id",
           "descricao", "evidencia", "confianca", "modelo_detector"]
COLS_DEC = ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao",
            "texto_sugerido", "justificativa", "decisao_humana", "operador", "decidido_em", "texto_final"]
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

erros, avisos = [], []

def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

def ler(caminho):
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return r.fieldnames or [], list(r)

def confere_colunas(nome, achadas, esperadas):
    if achadas[:len(esperadas)] != esperadas:
        erros.append(f"{nome}: colunas {achadas} != esperado {esperadas}")
        return False
    return True

def valida_previsoes(nome, caminho):
    cols, linhas = ler(caminho)
    if not confere_colunas(nome, cols, COLS_PREV):
        return
    _, pedidos = ler(PEDIDOS[nome])
    chaves_ped = {(p["feita_em"], p["id_veiculo"], p["stop_id"]) for p in pedidos}
    vistas, formato_ruim, antes, longe, fora = set(), 0, 0, 0, 0
    for l in linhas:
        k = (l["feita_em"], l["id_veiculo"], l["stop_id"])
        if k not in chaves_ped:
            fora += 1
            continue
        if k in vistas:
            continue  # o avaliador usa a primeira linha de cada chave
        vistas.add(k)
        c = l["chegada_prevista"].strip()
        if not c:
            continue
        if not ISO_UTC.match(c):
            formato_ruim += 1
            continue
        delta = ts(c) - ts(l["feita_em"])
        if delta < 0:
            antes += 1
        elif delta > 3600:
            longe += 1
    preenchidas = sum(1 for l in linhas
                      if (l["feita_em"], l["id_veiculo"], l["stop_id"]) in chaves_ped and l["chegada_prevista"].strip())
    faltando = len(chaves_ped - vistas)
    print(f"{nome}: {len(linhas)} linhas, {len(chaves_ped)} pedidos, {preenchidas} com previsão")
    if faltando:
        erros.append(f"{nome}: {faltando} pedidos sem linha no arquivo (contam como erro)")
    vazias = len(vistas) - preenchidas
    if vazias > 0:
        erros.append(f"{nome}: {vazias} pedidos com chegada_prevista vazia (contam como erro)")
    if formato_ruim:
        erros.append(f"{nome}: {formato_ruim} horários fora do formato UTC AAAA-MM-DDTHH:MM:SSZ")
    if antes:
        avisos.append(f"{nome}: {antes} previsões anteriores a feita_em")
    if longe:
        avisos.append(f"{nome}: {longe} previsões mais de 60 min depois de feita_em (só contam chegadas em até 20 min)")
    if fora:
        avisos.append(f"{nome}: {fora} linhas que não estão nos pedidos (serão ignoradas)")
    if len(linhas) - fora > len(vistas):
        avisos.append(f"{nome}: chaves repetidas; o avaliador usa só a primeira")
    ids_num = [l["stop_id"] for l in linhas[:2000] if l["stop_id"].isdigit()]
    if ids_num:
        avisos.append(f"{nome}: stop_id só com dígitos ({ids_num[0]}); confira se zeros à esquerda não se perderam")

def valida_eventos(caminho):
    cols, linhas = ler(caminho)
    if not confere_colunas("eventos.csv", cols, COLS_EV):
        return {}
    print(f"eventos.csv: {len(linhas)} eventos")
    for i, l in enumerate(linhas, 2):
        if not ISO_UTC.match(l["detectado_em"]):
            erros.append(f"eventos.csv:{i}: detectado_em fora do formato UTC")
        if not l["evidencia"].strip():
            erros.append(f"eventos.csv:{i}: evento sem evidência")
        if not l["modelo_detector"].strip():
            erros.append(f"eventos.csv:{i}: modelo_detector vazio")
        try:
            if not 0 <= float(l["confianca"]) <= 1:
                raise ValueError
        except ValueError:
            erros.append(f"eventos.csv:{i}: confianca deve ser número entre 0 e 1")
    return {l["id_evento"]: l for l in linhas}

def valida_decisoes(caminho, eventos):
    cols, linhas = ler(caminho)
    if not confere_colunas("decisoes.csv", cols, COLS_DEC):
        return
    print(f"decisoes.csv: {len(linhas)} decisões")
    for i, l in enumerate(linhas, 2):
        for campo in ("decisao_humana", "operador", "decidido_em", "modelo_triagem"):
            if not l[campo].strip():
                erros.append(f"decisoes.csv:{i}: {campo} vazio (é preciso haver uma pessoa decidindo)")
        if l["decisao_humana"] and l["decisao_humana"] not in ("aceitou", "rejeitou", "ajustou"):
            avisos.append(f"decisoes.csv:{i}: decisao_humana '{l['decisao_humana']}' fora de aceitou/rejeitou/ajustou")
        if l["modelo_triagem"].strip().lower() == "demonstracao" or "[demonstração]" in l["justificativa"]:
            erros.append(f"decisoes.csv:{i}: decisão de demonstração (seed); só decisões reais vão para a entrega")
        ev = eventos.get(l["id_evento"])
        if eventos and not ev:
            erros.append(f"decisoes.csv:{i}: id_evento {l['id_evento']} não existe em eventos.csv")
        if ev and ev["modelo_detector"].strip() == l["modelo_triagem"].strip():
            erros.append(f"decisoes.csv:{i}: modelo_triagem igual ao modelo_detector "
                         "(a triagem precisa de modelo diferente, ou o README tem de declarar isso)")
    if linhas:
        conc = sum(l["decisao_humana"] == "aceitou" for l in linhas) / len(linhas)
        print(f"  concordância IA x operador (aceitou): {conc:.0%} (meta da Prefeitura: 85%)")

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="pasta com as entregas")
    a = ap.parse_args()
    pastas = [a.dir] if a.dir else [RAIZ, os.path.join(RAIZ, "entregas")]
    def acha(nome):
        for p in pastas:
            c = os.path.join(p, nome)
            if os.path.exists(c):
                return c
        return None
    for nome in PEDIDOS:
        c = acha(nome)
        if c:
            valida_previsoes(nome, c)
        else:
            erros.append(f"{nome}: não encontrado (entrega obrigatória)")
    eventos = {}
    c = acha("eventos.csv")
    if c:
        eventos = valida_eventos(c)
    else:
        avisos.append("eventos.csv: não encontrado (opcional, mas pesa no Nível 2)")
    c = acha("decisoes.csv")
    if c:
        valida_decisoes(c, eventos)
    else:
        avisos.append("decisoes.csv: não encontrado (opcional, mas pesa no Nível 3)")
    for e in erros:
        print("ERRO  ", e)
    for w in avisos:
        print("AVISO ", w)
    print("OK, formato aceito." if not erros else f"{len(erros)} erro(s).")
    sys.exit(1 if erros else 0)

if __name__ == "__main__":
    main()
