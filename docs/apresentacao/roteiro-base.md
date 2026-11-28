# Olho no Busão · Apresentação base (versão 3, 14h10)

Para a designer montar a apresentação final, que será projetada. Pitch de **6 minutos**. **Fala no máximo 5min30**: o roteiro soma cerca de 5min40, então corte 10 s (sugestão: slide 12), com 13 slides. A identidade visual está em `docs/IDENTIDADE.md`. **Todo número usado aqui está em `docs/apresentacao/numeros.md`, com fonte.**

- **Números marcados `[A PREENCHER]` só entram com o valor real medido.** Nunca invente nem arredonde para cima: os jurados conferem.
- **Não use** brasão, logotipo ou cores da Prefeitura, nem o nome "1746". Não somos canal oficial.
- **Fonte dos dados**, sempre que houver número de mobilidade: "SMTR, Prefeitura do Rio de Janeiro".

---

## 1. Capa (10 s)
- **Olho no Busão**
- Saiba quando chega. Avise quando falha.
- Builders Day Rio · Trilha Prefeitura do Rio · Desafio 10 (SMTR)
- Nomes do time
- *Visual:* logo grande e um ônibus estilizado. Nada de foto de ônibus real com placa.

## 2. A dor (30 s)
- Cerca de **3 milhões de passageiros por dia** no transporte municipal do Rio.
- No ponto, ninguém sabe quando o próximo ônibus chega.
- A reclamação do passageiro chega solta, sem prova, e atraso ou ônibus que não passou só é apurado no dia seguinte.
- A cidade **já sabe onde cada ônibus está** (GPS), mas não cruza isso com o que o passageiro vive.
- *Visual:* pessoa no ponto olhando o relógio, com um balão "e aí, vem ou não vem?".
- *Fonte:* SMTR, Prefeitura do Rio de Janeiro (README do desafio, `mobilidade/README.md`).

## 3. A solução em uma frase (15 s)
> O cidadão fiscaliza o ônibus pelo WhatsApp, de forma anônima, e cada denúncia é **conferida automaticamente pelo GPS da SMTR** antes de chegar ao servidor da Prefeitura, que decide.

- E o mesmo WhatsApp responde **quando o próximo ônibus chega** no ponto mais perto de você.

## 4. Como funciona (30 s)
Fluxo em 4 blocos, da esquerda para a direita:

1. **Cidadão no WhatsApp**: pede a previsão ou faz uma denúncia.
2. **Agente de IA**: entende o pedido, pergunta só o que falta e identifica o ônibus pelo GPS.
3. **Verificação pelo GPS**: regras conferem se o ônibus estava lá, passou direto, demorou ou desviou. Um segundo modelo de IA avalia e recomenda.
4. **Servidor no portal**: vê a evidência e decide (aceita, rejeita ou ajusta). A decisão fica registrada.

- *Visual:* diagrama com ícones, na cor `marca`.

## 5. Funcionalidades (40 s)
Duas colunas: **Para o cidadão** e **Para a Prefeitura**. Cada item leva um selo. Situação às 14h10, conferida no código. **Às 16h45 a Elaine confirma no deploy:** "Pronto" só vira **No ar** se funcionar na demo; se não funcionar, o item vai para "Próximo passo".

| Para o cidadão | Selo |
| --- | --- |
| Previsão de chegada no ponto mais perto, a partir da localização | **Pronto** |
| Denúncia anônima em conversa, com protocolo `FO-XXXXXX` | **Pronto** |
| Identificação automática do ônibus pelo GPS ("foi o D53622?") | **Pronto** |
| Consulta do andamento da denúncia pelo protocolo | **Pronto** |
| Mesmo atendente no WhatsApp e no **chat do site** (sem cadastro, sem app) | **Pronto** |
| "Me avise quando o ônibus estiver chegando" | **Próximo passo** |

| Para a Prefeitura (portal) | Selo |
| --- | --- |
| Verificação automática de cada denúncia pelo GPS, com selo e evidência | **Pronto** |
| Recomendação de uma segunda IA e decisão do servidor registrada | **Pronto** |
| Painel e ranking das linhas e dos ônibus mais denunciados | **Pronto** |
| **Detector de problemas mesmo sem denúncia:** ônibus em comboio, buraco de intervalo e desvio (539 alertas nos dois sábados do caso principal, 03 e 10/01/2026) | **Pronto** |
| **Alertas do GPS triados pela IA e decididos pelo servidor**, no mesmo fluxo das denúncias, com selo "Alerta do GPS" | **Pronto** |
| Exportação dos eventos e das decisões nos formatos da SMTR | **Pronto** |
| Mapa das denúncias no portal | **Pronto** |
| Regularidade de cada linha medida pelo GPS (intervalo real × planejado) | **Próximo passo** |

- Selos: **No ar** / **Pronto** (cor `sucesso`), **Hoje à tarde** (cor `alerta`), **Próximo passo** (cor `neutro`).
- *Mensagem-chave:* a denúncia do cidadão e o GPS se confirmam. Quando os dois apontam o mesmo problema no mesmo trecho, a Prefeitura tem prova, não só reclamação. E o GPS avisa mesmo quando ninguém reclama.
- *Visual:* ícone por funcionalidade. Os dois itens em negrito são os diferenciais: dê destaque.

## 6. Demonstração: previsão de chegada (35 s)
- O cidadão manda a localização, recebe o ponto mais próximo e as linhas, e a previsão: "Seu 483 chega em 4 min".
- **Demo ao vivo** (a rubrica pede), com print de reserva caso a rede caia. **[A PREENCHER: print de reserva]**

## 7. Demonstração: denúncia anônima (35 s)
- "O 629 passou direto no meu ponto". O agente confirma a linha, o local e o horário, sugere o ônibus provável pelo GPS e gera o protocolo `FO-XXXXXX`.
- O aviso que aparece na conversa: **"Sua denúncia é anônima: não guardamos seu número."**
- *Visual:* print da conversa. **[A PREENCHER: print da demo]**

## 8. O GPS confere a denúncia (30 s)
| Relato | O que o GPS verifica |
| --- | --- |
| Passou direto | O ônibus passou pelo ponto sem parar? |
| Demora ou não passou | O intervalo entre os ônibus ficou bem acima do normal da linha? |
| Desvio | O ônibus andou fora de todos os trajetos da linha (mais de 250 m, em 3 registros seguidos)? |
| Velocidade | Passou de 70 km/h em mais de um trecho? |
| Lotação, conservação, conduta | O GPS não vê. Fica sinalizado e conta no ranking |

- Resultado: **GPS confirma o relato**, **sem evidência**, **inconclusivo** ou **não verificável**.
- *Mensagem-chave:* denúncia é relato a verificar, nunca acusação. Quem decide é uma pessoa.
- *Visual:* os 4 selos coloridos (sucesso, perigo, alerta, neutro).

## 9. O portal da Prefeitura (30 s)
- Painel com denúncias por tipo, por horário e por situação.
- **Ranking** das linhas e dos ônibus mais denunciados, com quantas denúncias o GPS confirmou.
- Detalhe da denúncia com a evidência e a recomendação da IA; o servidor decide.
- **Alertas do GPS** (comboio, buraco de intervalo, desvio) entram na mesma fila, com o selo "Alerta do GPS": a IA recomenda e o servidor decide.
- Exportação dos dados (eventos e decisões).
- **Chat do site:** o mesmo atendente do WhatsApp, para quem não quer usar o WhatsApp.
- *Visual:* print do portal. **[A PREENCHER: print]**

## 10. O que entregamos do desafio oficial (25 s)
| Nível da SMTR | Meta da Prefeitura | Nosso resultado |
| --- | --- | --- |
| 1. Previsão de chegada | 90% dos casos com erro de até 2 min | **78,6%** nos 5 exemplos oficiais (3.295 de 4.193 pedidos com resposta conhecida; linha de base oficial nos mesmos exemplos: de 26,1% a 46,9%). 100% dos 42.480 pedidos do caso principal respondidos |
| 2. Detector de eventos | Alerta em até 2 min | **539** eventos candidatos com evidência (231 comboios, 182 buracos, 126 desvios) nos sábados 03 e 10/01/2026 do caso principal |
| 3. Triagem com humano | 85% de concordância IA × operador | **80,6%** (25 de 31 decisões reais do dia, denúncias e alertas do GPS); abaixo da meta, e o número aponta onde calibrar o verificador |

- *Sobre o 78,6%:* validação honesta. O motor foi calibrado só com outros sábados (07 e 14/11), sem o dia avaliado (21/11). A nota dos casos principal e adicional é calculada pelos jurados: não cite número para eles.
- *Visual sugerido:* barras por linha (629, 557, 483, 867, 863), nossa barra ao lado da linha de base, com a meta de 90% tracejada. Valores em `numeros.md`.
- *Atenção:* a concordância só entra se vier de decisões reais do dia, nunca dos dados de demonstração.

## 11. Confiança e privacidade (20 s)
- **Anônimo de verdade:** nenhum telefone, nome ou contato é gravado, nem codificado. O cidadão acompanha a denúncia só pelo protocolo.
- **Evento não é fato:** tudo vem com evidência e grau de confiança.
- **Dois verificadores de natureza diferente:** regras sobre o GPS detectam, um modelo de IA avalia. A **pessoa decide**, e a decisão fica registrada.
- **Segurança:** nenhum cidadão vê dado de denúncia (nem a própria IA mostra); o portal da Prefeitura exige token. A IA nunca inventa recomendação: se falhar, a triagem fica pendente.

## 12. Engenharia (20 s)
- Dados reais da SMTR: GPS da frota e GTFS (linhas, pontos e trajetos). Calibrado em 222.870 chegadas de três sábados, sem fine-tuning: tempo típico de cada trecho entre pontos.
- Lida com dado sujo: relógio errado, registros repetidos (cerca de 4%), ônibus sem trajeto (22% dos registros). Na dúvida, o resultado é "inconclusivo", nunca "improcedente".
- Só usa o dado disponível no momento da previsão (regra de corte da SMTR).
- Testamos e descartamos: corrigir a previsão pelo ritmo recente do ônibus piorou o resultado, então ficou desligado.
- Stack: Python (FastAPI), React, Claude (Anthropic), WhatsApp Cloud API, num container com HTTPS, no ar em https://vps-testes-olho-no-busao.araxxs.easypanel.host (atalho: https://tinyurl.com/olhonobusao).
- Testes automatizados: 232 (`pytest -q`, 17h22).

## 13. Próximos passos e encerramento (20 s)
- Próximos passos: "me avise quando chegar", regularidade de cada linha (intervalo real × planejado; frota na rua × prevista), mapa dos pontos críticos da cidade, qualidade do GPS por operadora, integração com a central de atendimento da Prefeitura e feed aberto para apps de transporte (GTFS-realtime).
- **Teste agora:** QR code do WhatsApp e link do portal. portal https://tinyurl.com/olhonobusao e WhatsApp wa.me/5521990874921 (a designer gera o QR desses dois links).
- Olho no Busão · Saiba quando chega. Avise quando falha.

---

### Checklist da designer
- [ ] Identidade aplicada (cores, fontes, logo de `portal/public/marca/`)
- [ ] Texto grande e legível na projeção (no máximo 6 linhas por slide)
- [ ] Todo `[A PREENCHER]` substituído por um valor real, ou o item removido
- [ ] Fonte "SMTR, Prefeitura do Rio de Janeiro" nos slides com dados
- [ ] Nenhum elemento oficial da Prefeitura
