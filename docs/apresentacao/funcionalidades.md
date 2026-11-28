# Olho no Busão · Funcionalidades (para a apresentação)

Situação às 14h10, conferida no código. Para montar os slides 5 a 9 do `roteiro-base.md`. Números só de `numeros.md`.

**Selos:** **Pronto** = funciona e tem teste; vira **No ar** quando a Elaine confirmar no deploy às 16h45. **Hoje à tarde** = em construção. **Próximo passo** = ideia para depois do hackathon (não mostrar como feito).

## Em uma frase
O cidadão pergunta "quando chega?" ou denuncia o ônibus, de forma anônima, pelo WhatsApp ou pelo chat do site. O GPS da SMTR confere cada denúncia, e também acha problemas sozinho. Uma IA recomenda, e o servidor da Prefeitura decide.

---

## Para o cidadão

### 1. Previsão de chegada no ponto mais perto · **Pronto**
- **O que faz:** o cidadão manda a localização; o atendente acha o ponto mais próximo, lista as linhas que passam ali e diz em quantos minutos o próximo ônibus chega.
- **Como:** posição real de cada ônibus pelo GPS ao vivo da SMTR, projetada no trajeto da linha, mais o tempo típico de cada trecho entre pontos (aprendido com 222.870 chegadas de sábados anteriores).
- **Resultado:** 78,6% das previsões com erro de até 2 min nos 5 exemplos oficiais (linha de base oficial: de 26,1% a 46,9%).
- **Frase para o slide:** "Seu 483 chega em 4 min."

### 2. Denúncia anônima em conversa · **Pronto**
- **O que faz:** o cidadão escreve do jeito que fala ("o 629 passou direto no meu ponto"). O atendente de IA entende, pergunta só o que falta (linha, local, horário) e gera um protocolo `FO-XXXXXX`.
- **Tipos:** passou direto, demora, não passou, desvio, velocidade, lotação, conservação, conduta.
- **Anonimato de verdade:** não gravamos telefone, nome nem nada do cidadão, nem codificado. Se ele escrever um telefone ou e-mail no relato, o sistema apaga antes de gravar. A localização é guardada arredondada (cerca de 100 m).
- **Frase da conversa:** "Sua denúncia é anônima: não guardamos seu número."

### 3. Identificação automática do ônibus · **Pronto**
- **O que faz:** pelo GPS, o atendente vê quais ônibus da linha estavam perto do local naquele horário e pergunta: "Foi o D53622?". O cidadão não precisa saber o número do ônibus.

### 4. Acompanhar a denúncia pelo protocolo · **Pronto**
- **O que faz:** o cidadão manda o protocolo e recebe a situação (recebida, em verificação, aguardando decisão, procedente, improcedente).

### 5. Chat no site · **Pronto**
- **O que faz:** o mesmo atendente do WhatsApp numa página do site (`/chat`), sem cadastro e sem app. Tem botão "Enviar minha localização" e sugestões prontas.
- **Por que importa:** quem não quer usar o WhatsApp também é atendido, e serve de plano B na demo.

### 6. "Me avise quando o ônibus estiver chegando" · **Próximo passo**

---

## Para a Prefeitura (portal do servidor)

### 7. Verificação automática de cada denúncia pelo GPS · **Pronto** (diferencial)
- **O que faz:** assim que a denúncia chega, regras conferem o GPS daquele horário e local:

| Relato | O que o GPS confere |
| --- | --- |
| Passou direto | O ônibus passou pelo ponto sem parar? |
| Demora ou não passou | O intervalo entre os ônibus ficou bem acima do programado para a linha? |
| Desvio | O ônibus andou fora de todos os trajetos da linha (mais de 250 m, em 3 registros seguidos)? |
| Velocidade | Passou de 70 km/h em mais de um trecho? |
| Lotação, conservação, conduta | O GPS não vê: fica sinalizado e conta no ranking |

- **Selos do resultado:** GPS confirma o relato · sem evidência · inconclusivo · não verificável.
- **Princípio:** denúncia é relato a verificar, nunca acusação. Na dúvida, "inconclusivo", nunca "improcedente".

### 8. Recomendação de uma segunda IA e decisão do servidor · **Pronto** (diferencial)
- **O que faz:** um modelo de IA diferente (não é o mesmo das regras) lê a evidência e recomenda procedente, improcedente ou inconclusiva, com justificativa. O servidor vê tudo no detalhe da denúncia e decide: procedente só confirmando (pontua no ranking, sem equipe em campo; ex.: excesso de velocidade), procedente enviando para fiscalização (abre ação para a equipe de campo), improcedente ou inconclusiva e arquivada (não pontua). O portal registra se ele aceitou, rejeitou ou ajustou a recomendação. A decisão fica registrada com nome e horário.
- **Mensagem:** a IA ajuda, a pessoa decide.

### 9. Detector de problemas mesmo sem denúncia · **Pronto** (diferencial)
- **O que faz:** varre o GPS de toda a frota e acha sozinho: **ônibus em comboio** (dois da mesma linha colados), **buraco de intervalo** (muito tempo sem ônibus) e **desvio de trajeto**.
- **Resultado:** 539 alertas nos dois sábados do caso principal, 03 e 10/01/2026 (231 comboios, 182 buracos, 126 desvios), cada um com evidência e grau de confiança.

### 10. Alertas do GPS triados pela IA e decididos pelo servidor · **Pronto**
- **O que faz:** os alertas de maior confiança entram na mesma fila das denúncias, com o selo "Alerta do GPS". A IA recomenda e o servidor decide, igual às denúncias. Há filtro por origem (cidadão ou GPS).
- **Mensagem-chave:** quando a denúncia do cidadão e o alerta do GPS apontam o mesmo problema, a Prefeitura tem prova, não só reclamação. E o GPS avisa mesmo quando ninguém reclama.

### 11. Painel e ranking · **Pronto**
- Denúncias por tipo, por horário e por situação; ranking das linhas e dos ônibus mais denunciados, com quantas o GPS confirmou. Conta só denúncias de cidadãos (alertas não inflam o ranking).

### 12. Exportação nos formatos da SMTR · **Pronto**
- Eventos e decisões em CSV, no formato do desafio. Só dados reais: exemplos de demonstração nunca entram.

### 13. Mapa das denúncias no portal · **Pronto**
- Mapa da cidade com cada denúncia colorida pela situação; clique abre o detalhe.

### 14. Regularidade de cada linha (intervalo real × programado; frota na rua × prevista) · **Próximo passo**

---

## Confiança (slide 11)
- Anônimo de verdade (itens 2 e 5).
- Evento não é fato: tudo vem com evidência e grau de confiança.
- Dois verificadores de natureza diferente: regras sobre o GPS detectam, um modelo de IA avalia, a pessoa decide e fica registrado.
- Segurança: nenhum cidadão vê dado de denúncia, nem pela IA (ela só diz a situação do próprio protocolo). O portal da Prefeitura pede token ao abrir. Em emergência (assédio, agressão, furto), a IA orienta ligar 190, 180 ou 193.
- A IA nunca inventa: se o modelo falhar, a recomendação fica pendente, sem resposta pronta no lugar.
- **Na demo:** deixar o token já salvo no navegador da apresentação (o portal pede ao abrir).
- Só usamos o dado de GPS disponível no momento (regra de corte da SMTR): nada de "olhar o futuro".

## O que NÃO dizer
- Não citar concordância IA × servidor nem "no ar" antes da confirmação das 16h45.
- Não mostrar "me avise", regularidade, "atraso" ou "viagem que não saiu" como prontos.
- Não usar brasão, cores ou o nome "1746" da Prefeitura: não somos canal oficial.
