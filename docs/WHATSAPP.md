# WhatsApp (Meta Cloud API): v0

Código em `app/whatsapp/`:

| Arquivo | Papel |
| --- | --- |
| `webhook.py` | `GET /webhook/meta` (verificação) e `POST /webhook/meta` (assinatura, dedup, background) |
| `mensagem.py` | `MensagemRecebida` e a normalização do payload (texto, localização, botão, outro) |
| `meta.py` | Envio: `enviar_texto`, `enviar_botoes`, `pedir_localizacao`, `marcar_como_lida` |
| `sessao.py` | Estado da conversa só em memória, 30 min. Único lugar onde o wa_id fica guardado |
| `dispatcher.py` | `tratar_mensagem(msg)`: onde o agente de IA será plugado (hoje: menu fixo) |
| `privacidade.py` | `mascarar_telefone` / `mascarar_texto`, usados em todo log |

**Anonimato:** o wa_id (telefone) nunca vai para banco, arquivo ou log em claro. Nos logs ele aparece como `5521*****1234`. Para ligar uma conversa a um registro no banco, use `Sessao.id_anonimo` (aleatório, não deriva do telefone).

**Rode com 1 worker**: sessão e deduplicação ficam na memória do processo.

## Variáveis de ambiente (.env)

| Variável | Para quê |
| --- | --- |
| `APP_ENV` | `dev` ou `prod`. Em `prod`, sem `META_APP_SECRET` todo POST é recusado (403) |
| `META_PHONE_NUMBER_ID` | ID do número no painel (WhatsApp > Configuração da API). Usado na URL de envio |
| `META_ACCESS_TOKEN` | Token de acesso (o temporário dura 24 h; para a demo, gere um de usuário do sistema) |
| `META_APP_SECRET` | Chave secreta do app (Configurações do app > Básico). Valida o `X-Hub-Signature-256` |
| `META_VERIFY_TOKEN` | Texto qualquer que você inventa e repete no painel ao registrar o webhook |
| `META_GRAPH_VERSION` | Versão da Graph API, padrão `v23.0` |
| `META_PHONE_NUMBER` | Número exibido (só informativo) |

Sem `META_ACCESS_TOKEN` ou `META_PHONE_NUMBER_ID`, o webhook funciona mas as respostas não são enviadas (aviso no log).

## Registrar o webhook no painel da Meta

1. Suba o servidor com HTTPS válido (Caddy na VPS).
2. No app da Meta: **WhatsApp > Configuração > Webhook > Editar**.
   - **URL de callback:** `https://<dominio>/webhook/meta`
   - **Token de verificação:** o mesmo valor de `META_VERIFY_TOKEN`
3. Clique em **Verificar e salvar**. A Meta faz um GET e espera o `hub.challenge` de volta.
4. Em **Campos do webhook**, assine o campo **`messages`**.
5. Teste rápido do GET:
   ```bash
   curl "https://<dominio>/webhook/meta?hub.mode=subscribe&hub.verify_token=SEU_TOKEN&hub.challenge=123"
   # deve imprimir 123
   ```

## Testar localmente

```bash
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

Salve um payload de exemplo em `msg.json`:

```json
{"object":"whatsapp_business_account","entry":[{"id":"WABA","changes":[{"field":"messages","value":{
  "messaging_product":"whatsapp","metadata":{"display_phone_number":"5521900000000","phone_number_id":"123"},
  "contacts":[{"profile":{"name":"Teste"},"wa_id":"5521999999999"}],
  "messages":[{"from":"5521999999999","id":"wamid.teste1","timestamp":"1764331200","type":"text","text":{"body":"oi"}}]
}}]}]}
```

Com `APP_ENV=dev` e `META_APP_SECRET` vazio, a assinatura não é exigida:

```bash
curl -X POST http://localhost:8000/webhook/meta -H "Content-Type: application/json" --data-binary @msg.json
```

Com `META_APP_SECRET` preenchido, assine o corpo:

```bash
SIG=$(.venv/Scripts/python -c "import hmac,hashlib,sys;print(hmac.new(sys.argv[1].encode(),open('msg.json','rb').read(),hashlib.sha256).hexdigest())" "$META_APP_SECRET")
curl -X POST http://localhost:8000/webhook/meta -H "Content-Type: application/json" \
  -H "X-Hub-Signature-256: sha256=$SIG" --data-binary @msg.json
```

Troque o `id` da mensagem a cada envio: ids repetidos são descartados (dedup). Para localização use `"type":"location","location":{"latitude":-22.9068,"longitude":-43.1729}`; para botão, `"type":"interactive","interactive":{"type":"button_reply","button_reply":{"id":"previsao","title":"Previsão de chegada"}}` (ids: `previsao`, `denuncia`).

Testes automatizados (sem rede): `.venv/Scripts/python -m pytest tests/test_whatsapp.py -q`

## Limitações do número de teste

- O número de teste da Meta só envia mensagens para **até 5 destinatários cadastrados** (WhatsApp > Configuração da API > "Para"). Quem não está na lista não recebe resposta (erro 131030 no log). Por isso o jurado precisa de outro caminho se o número não for de produção (ver `docs/REGRAS.md`, W1).
- Celulares do Brasil: o `wa_id` que chega pode vir **sem o 9** (ex.: `552199087492`). Se der erro 131030 para um número que está cadastrado, cadastre também a versão sem o 9 depois do DDD (o log mostra quantos dígitos chegaram: `5521****7492` = 12 dígitos).
- Fora da janela de 24 h desde a última mensagem do cidadão, só é possível enviar templates aprovados (a v0 só responde, então não é afetada).
- `pedir_localizacao` (location request) aparece só no app do celular, não no WhatsApp Web/desktop.

## WhatsApp Web e Desktop não exibem mensagens interativas

Botões de resposta e o pedido de localização (`location_request_message`) aparecem no computador como "Não foi possível carregar a mensagem". Por isso **não enviamos nenhuma mensagem interativa**: tudo vai em texto simples, inclusive a instrução de como enviar a localização (`dispatcher._pedir_localizacao`). A localização só sai pelo celular (clipe > Localização); no computador, o cidadão escreve o nome do ponto, da rua ou de uma referência (ferramenta `buscar_ponto`).
