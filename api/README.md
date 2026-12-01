# API — Painel do Motorista (gestão de veículos)

## Instalação

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Sobe em `http://127.0.0.1:5000` com SQLite (arquivo `api/dev.db`, criado sozinho na primeira execução). A mesma porta entrega o front-end: abra `http://127.0.0.1:5000`. Em dev, e-mails não são enviados de
verdade — o link/token aparece no log do servidor.

## Envio de e-mail com Gmail

- Em desenvolvimento, `MAIL_USERNAME` e `MAIL_PASSWORD` configuram SMTP do Gmail. Use uma Senha de app do Google, não a senha normal da conta. Sem SMTP, o e-mail de teste aparece no log.
- Em produção (`ENV=production`), o backend envia pela Gmail API via HTTPS, sem SMTP. Isso permite o envio no Render Free, que bloqueia as portas SMTP comuns.
- Configure no ambiente do backend: `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN` e `MAIL_USERNAME` (endereço Gmail autenticado). `GMAIL_SENDER` é opcional; use apenas o endereço autenticado ou um alias autorizado no Gmail.
- No Google Cloud, habilite a Gmail API, configure o consentimento OAuth e autorize o escopo `https://www.googleapis.com/auth/gmail.send` para obter um refresh token. Mantenha ID, segredo e token somente nas variáveis de ambiente do servidor; nunca os coloque no frontend ou no Git.
- O fluxo de produção não usa `MAIL_PASSWORD`, `RESEND_API_KEY` ou `MAIL_FROM`.

## Deploy no Render

O backend fica na pasta `api`. Se o **Root Directory** do serviço for `api`, use:

- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`

Se o **Root Directory** ficar vazio (raiz do repositório), use:

- Build Command: `pip install -r api/requirements.txt`
- Start Command: `gunicorn --chdir api app:app --bind 0.0.0.0:$PORT`

O comando `gunicorn` inicia o servidor e deve ficar em **Start Command**, não em **Build Command**.

## Arquitetura

```
routes/       -> recebe a requisição, repassa pro controller.
controllers/  -> valida e chama o service, formata a resposta.
validators/   -> valida formato/tipo dos dados.
services/     -> regra de negócio, acesso ao banco.
database/     -> models (Usuario, Veiculo, Pneu, Sinistro, SinistroFoto, Manutencao).
utils/        -> hash, token, e-mail, upload de arquivo.
pagamentos/   -> STUB -- ponto único onde a integração de pagamento vai entrar.
ocr/          -> STUB -- ponto único onde a extração do CRLV vai entrar.
```

Arquivos enviados (comprovantes, fotos, B.O.) ficam em `uploads/`, fora do banco
— o banco só guarda o caminho relativo.

---

## Cobertura por tela do painel

### Visão geral
- `GET /veiculos/<id>` retorna `km_atual`, as últimas trocas programadas e seus intervalos reais, alinhamento e status/vencimentos de IPVA e licenciamento.
- `GET /veiculos/<id>/relatorio` retorna gasto do período e custo por km.
- **Atualizar km atual**: `POST /veiculos/<id>/quilometragem` com `{"km": 42000}`. A quilometragem não pode diminuir; cada leitura é registrada.

### Meu carro
- Cadastro manual: `POST /veiculos`, incluindo o `chassi` (opcional; exatamente 17 caracteres quando informado).
- Upload do CRLV: `POST /veiculos/<id>/crlv` (multipart, campo `arquivo`); salva o arquivo sem tentar ler seus dados e informa `tem_crlv` na resposta do veículo.
- A rota `POST /veiculos/ocr-crlv` continua como stub legado, mas não é usada pela interface.
- Limite por plano: aplicado automaticamente em `veiculo_criar` (retorna `403` se estourar).

### Manutenções
- `POST /manutencoes`: registra data e km históricos sem reduzir o hodômetro atual.
- Para trocas programadas, `programada_tipo` aceita `oleo`, `correia` ou `pneus`; grava periodicidade em km e os campos específicos do serviço.
- Os alertas usam a troca programada mais recente. Registros antigos sem periodicidade continuam no histórico, mas não geram uma previsão inventada.

### Óleo & correia
- Já incluídos em `GET /veiculos/<id>` → chaves `oleo` e `correia`, com última troca, intervalo, próxima troca e km restantes quando os dados existem.

### Pneus
- `GET /veiculos/<id>/pneus` → os 5 registros (criados automaticamente no cadastro do veículo).
- Alerta de alinhamento vem em `GET /veiculos/<id>` → `alinhamento.status` / `alinhamento.data`.

### Impostos
- `PUT /veiculos/<id>/impostos` → status, valor e vencimento do IPVA e licenciamento.
- **Upload real de comprovante**: `POST /veiculos/<id>/impostos/ipva/comprovante` (multipart, campo `arquivo`) e o mesmo pra `licenciamento`.
- **Ver o comprovante**: `GET /veiculos/<id>/impostos/ipva/comprovante` devolve o arquivo de verdade (com checagem de dono).

### Sinistros
- `POST /veiculos/<id>/sinistros`: `tipo, data_ocorrido, local, descricao, seguro_acionado`.
- **Fotos de verdade** (não é mais um contador): `POST /veiculos/<id>/sinistros/<id>/fotos` (multipart, pode chamar várias vezes) e `GET .../fotos/<foto_id>` pra baixar.
- **B.O. de verdade**: `POST /veiculos/<id>/sinistros/<id>/bo` (multipart) e `GET .../bo` pra baixar.

### Relatórios
- `GET /veiculos/<id>/relatorio?de=YYYY-MM-DD&ate=YYYY-MM-DD`. Sem parâmetros, usa o mês atual por padrão.
- Retorna gastos de manutenções e abastecimentos, `quantidade_manutencoes`, `quantidade_abastecimentos`, custo por km quando há leituras suficientes e `grafico_por_mes`.

### Abastecimentos
- `GET/POST /veiculos/<id>/abastecimentos` — registra data, litros, álcool/gasolina e valor.
- `GET/POST /veiculos/<id>/quilometragem` — consulta e registra leituras do hodômetro.

### Perfil do motorista
- `GET/PUT /perfil`: `nome, cpf, cnh (opcional), telefone, endereco`. E-mail não é editável por aqui (evita sequestro de conta) — mudança de e-mail ficaria pra uma etapa própria, se um dia for necessária.

### Planos
- `usuario.plano` é uma string: `free`, `basico`, `plus` ou `premium`.
- **Trial de 1 mês**: todo cadastro nasce com `plano="free"`. Depois de 30 dias, `GET /planos/status` retorna `trial_expirado: true`, e qualquer criação (veículo, manutenção) passa a devolver `402`.
- `free` = 1 veículo. `basico` = 2. `plus` = 5. `premium` = ilimitado. (Preços de básico/plus/premium ainda não definidos — só o `free` tem preço certo: R$ 0.)
- `POST /planos/upgrade` com `{"plano": "plus"}` troca o plano na hora — **stub de pagamento**, não cobra nada de verdade ainda.

## Pagamento (`pagamentos/`)
Só existe `gateway_stub.py`, com uma função `processar_pagamento(usuario, plano_id)` que
sempre aprova sem cobrar. Quando vocês decidirem o gateway (Stripe, Mercado Pago, Pix)
e o que muda em cada plano, essa é a única função que precisa ser reescrita — o resto
do sistema já chama ela do jeito certo.

## OCR do CRLV (`ocr/`)
Só existe `crlv_stub.py`, que levanta um erro dizendo "ainda não implementado".
A rota `POST /veiculos/ocr-crlv` devolve `501` e não é usada pelo painel. A tela
"Meu carro" apenas envia o arquivo do CRLV para `POST /veiculos/<id>/crlv`.

---

## O que já foi testado com curl de verdade

- Cadastro, confirmação de e-mail, login, esqueci/resetar senha, expiração de JWT
- Plano free (1 veículo) → bloqueio no 2º veículo → upgrade libera
- Trial expirado (simulado) → bloqueia criação de manutenção com `402` → upgrade libera na hora
- Manutenção de óleo/correia/alinhamento/pneus atualizando o veículo automaticamente
- `garantia_dias` sendo salvo (com valor) e null (sem garantia)
- Upload e download real de: comprovante de IPVA, foto de sinistro (múltiplas), B.O.
- Bloqueio de extensão de arquivo inválida (`.exe` → 400)
- Isolamento entre usuários, inclusive pra arquivos (outro usuário não baixa arquivo alheio → 404)
- Relatório com total, custo por km e gráfico por mês, com filtro de data

## Notificações
- `GET /notificacoes` — alertas calculados a partir de manutenções programadas e vencimentos de impostos cadastrados.
- As trocas de óleo, correia dentada e pneus só geram alertas quando há registro com periodicidade em km.
- Para receber o lembrete de hodômetro mesmo com o app fechado, configure VAPID no `api/.env`:

```dotenv
VAPID_PUBLIC_KEY=<chave pública VAPID>
VAPID_PRIVATE_KEY=<chave privada VAPID ou caminho do arquivo PEM>
VAPID_CLAIMS_EMAIL=mailto:seu-email@dominio.com
LEMBRETE_KM_HORA=08:00
LEMBRETE_KM_AGENDADOR_ATIVO=1
```

Com `api` como diretório atual, gere o par com `vapid --gen`; obtenha a chave pública correspondente com `vapid --applicationServerKey --private-key <arquivo.pem>`. Mantenha o PEM privado somente no servidor e use o caminho dele em `VAPID_PRIVATE_KEY`. Reinicie a API e, no painel, abra **Notificações** e ative o lembrete. O fuso horário é detectado no navegador na inscrição; o envio ocorre às 08:00 de cada segunda-feira local. Push exige permissão do navegador e HTTPS (localhost é aceito para desenvolvimento). O processo da API precisa permanecer ativo para executar o agendamento.

As alterações do esquema são aditivas e executadas na inicialização; os registros existentes não são apagados. Manutenções podem ter data e quilometragem anteriores, sem reduzir o hodômetro atual. O histórico de abastecimentos e leituras é persistido por veículo.

## O que ainda falta

- OCR de verdade (hoje é stub)
- Pagamento de verdade (hoje é stub, sem cobrança)
- Preços definitivos de básico/plus/premium


## Pagamentos (Asaas)
- `POST /pagamentos/asaas/cobranca` (logado): cria a cobrança do plano e devolve `pagamento_url`.
- `POST /pagamentos/asaas/webhook` (público): o Asaas avisa o pagamento; o servidor confere o header `asaas-access-token` e muda o plano.
- `GET /pagamentos/meus`: pagamentos do usuário.
- No painel do Asaas, cadastre o webhook apontando para `https://SUA-API/pagamentos/asaas/webhook`, com o mesmo token do `ASAAS_WEBHOOK_TOKEN`, e marque os eventos de cobrança (PAYMENT_CONFIRMED, PAYMENT_RECEIVED, PAYMENT_OVERDUE, PAYMENT_REFUNDED).

## Admin
- `GET /admin/painel` e `PUT /admin/configuracoes`: só para e-mails listados em `ADMIN_EMAILS`. Tela: `Frontend-Painel/html/admin.html`.

## Assistente Gemini com Google Search
- Gere uma chave nova no [Google AI Studio](https://aistudio.google.com/apikey) e configure `GEMINI_API_KEY` no arquivo `api/.env`. Não reutilize a chave antiga que foi exposta anteriormente.
- O modelo padrão é `gemini-4-hydrogen`; ele pode ser alterado na tela Admin.
- Perguntas sobre registros do app usam o banco; especificações como pressão dos pneus e compatibilidade de peças devem usar Google Search. Para respostas vazias, o backend registra o motivo informado pelo Gemini e retorna erro em vez de uma resposta de sucesso enganosa.
- A Grounding com Google Search exige um projeto Gemini API com faturamento ativo. Consulte os [preços e limites atuais](https://ai.google.dev/gemini-api/docs/pricing) antes de habilitá-la.
- Reinicie a API depois de alterar o `.env`. A chave é usada somente no backend e não deve ser colocada no frontend ou enviada ao Git.
- Quando a busca for usada, o chat apresenta fontes e as sugestões de pesquisa do Google junto com a resposta. Fontes e sugestões não são armazenadas no histórico local do navegador.
