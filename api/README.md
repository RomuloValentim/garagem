# API — garagem.

## Instalação

Execute os comandos dentro da pasta `api`:

```bash
python -m venv venv
```

Ative o ambiente virtual antes de instalar dependências: `source venv/bin/activate` no Linux/macOS ou `.\venv\Scripts\Activate.ps1` no Windows PowerShell. Crie o arquivo de configuração copiando `.env.example` para `.env` (`cp .env.example .env` no Linux/macOS ou `Copy-Item .env.example .env` no PowerShell).

```bash
python -m pip install -r requirements.txt
python app.py
```

A API inicia em `http://127.0.0.1:5000`. Sem `DATABASE_URL`, usa SQLite em `api/dev.db`; com `DATABASE_URL`, aceita PostgreSQL. Em desenvolvimento, o Flask também serve os arquivos de `Frontend-Painel`, então abra `http://127.0.0.1:5000`. Em produção, frontend e API são serviços separados.

Copie `.env.example` para `.env` e preencha as configurações necessárias. Não coloque credenciais no frontend nem as envie ao Git. Em desenvolvimento, se o e-mail não estiver configurado, o link/token de confirmação ou recuperação aparece no log da API.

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

Em produção, configure pelo menos `ENV=production`, `DATABASE_URL`, `JWT_SECRET_KEY`, `KEY_API`, `APP_URL`, `FRONTEND_URL` e `CORS_ORIGINS`. Mantenha os segredos nas variáveis do serviço, nunca no repositório.

Uploads são gravados no diretório `api/uploads` (configurado como `UPLOAD_FOLDER`); o banco guarda apenas o caminho. Para preservar arquivos quando a instância for substituída ou redeployada, configure um Persistent Disk no Render montado no caminho efetivo de `UPLOAD_FOLDER`. Sem armazenamento persistente, os arquivos podem ser perdidos mesmo que os registros no banco permaneçam.

## Arquitetura

```
routes/       -> recebe a requisição, repassa pro controller.
controllers/  -> valida e chama o service, formata a resposta.
validators/   -> valida formato/tipo dos dados.
services/     -> regra de negócio, acesso ao banco.
database/     -> models (Usuario, Veiculo, Pneu, Sinistro, SinistroFoto, Manutencao).
utils/        -> hash, token, e-mail, upload de arquivo.
pagamentos/   -> fallback de pagamento simulado, usado sem ASAAS_API_KEY.
services/asaas_service.py -> cobrança real via Asaas, quando configurada.
ocr/          -> stub legado; a interface não oferece leitura automática do CRLV.
```

Arquivos enviados (CRLV, comprovantes, fotos e B.O.) ficam em `uploads/`, fora do banco — o banco só guarda o caminho relativo. A API aceita PDF/JPG/JPEG/PNG e limita uploads a 10 MB.

---

## Cobertura por tela do painel

### Visão geral
- `GET /veiculos/<id>` retorna `km_atual`, as últimas trocas programadas e seus intervalos reais, alinhamento e status/vencimentos de IPVA e licenciamento.
- `GET /veiculos/<id>/relatorio` retorna gasto do período e custo por km.
- **Atualizar km atual**: `POST /veiculos/<id>/quilometragem` com `{"km": 42000}`. A quilometragem não pode diminuir; cada leitura é registrada.

### Meu carro
- Cadastro manual: `POST /veiculos`, incluindo o `chassi` (opcional; exatamente 17 caracteres quando informado).
- Exclusão: `DELETE /veiculos/<id>` remove o veículo do usuário autenticado e seus registros relacionados (manutenções, pneus, sinistros, abastecimentos e leituras de quilometragem). A interface pede confirmação antes da exclusão.
- Upload do CRLV: `POST /veiculos/<id>/crlv` (multipart, campo `arquivo`); salva o arquivo sem tentar ler seus dados e informa `tem_crlv` na resposta do veículo. A rota exige autenticação e o veículo precisa pertencer ao usuário.
- A leitura por OCR não está implementada. `POST /veiculos/ocr-crlv` permanece como rota legada que responde `501`; a interface usa somente o upload.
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
- Limites cadastrados: `free` = 1 veículo; `basico` = 2; `plus` = 5; `premium` = ilimitado. O backend aplica esses limites ao criar veículos.
- Todo usuário começa em `free`, com período de 30 dias. Quando expira, o status informa `trial_expirado: true`; a criação de veículos e manutenções e o uso do chatbot são bloqueados com `402`. Isso não equivale a um bloqueio geral de todas as leituras e gravações.
- Os cards exibem recursos informativos, não permissões completas. Atualmente, só o limite de veículos é aplicado por plano; os endpoints de relatório e notificação não fazem controle de acesso por nível.
- O relatório da API retorna dados em JSON; não foi encontrada geração de PDF. As notificações implementadas são alertas no painel e lembrete semanal por Web Push; lembretes de manutenção por e-mail/WhatsApp, gestão de vários motoristas e suporte prioritário não têm implementação correspondente identificada no código.
- Preços pagos são configuráveis pelo Admin. Se estiverem zerados ou não definidos, a tela mostra “A definir”.

## Pagamentos (Asaas)

- A integração com Asaas está implementada, mas só é ativada quando `ASAAS_API_KEY` está configurada.
- Com Asaas ativo, `POST /planos/upgrade` cria uma cobrança e devolve `pagamento_url`; o plano só é alterado após confirmação por webhook.
- Sem `ASAAS_API_KEY`, o upgrade usa `pagamentos/gateway_stub.py`, que aprova a troca de plano sem cobrar. Esse modo é apenas para desenvolvimento/testes e não deve ser tratado como pagamento real.
- `ASAAS_AMBIENTE` aceita `sandbox` (padrão) ou `producao`. Configure também `ASAAS_WEBHOOK_TOKEN` e cadastre no Asaas o endereço `https://SUA-API/pagamentos/asaas/webhook`, com os eventos de cobrança pertinentes.
- `POST /pagamentos/asaas/cobranca` cria uma cobrança para o usuário autenticado. `POST /pagamentos/asaas/webhook` recebe eventos e valida o header `asaas-access-token`. `GET /pagamentos/meus` lista as cobranças do usuário.

## Testes automatizados

- Execute a suíte com `python -m unittest discover -s tests -v`, a partir da pasta `api`.
- Os testes existentes cobrem fluxos de autenticação, chat, upload de CRLV, configuração do banco, e-mail e manutenção retroativa.
- Esses testes não substituem a validação de integrações externas (Gmail, Asaas, Gemini) nem uma verificação completa do deploy de produção.

## Notificações
- `GET /notificacoes` — alertas calculados a partir de manutenções programadas e vencimentos de impostos cadastrados.
- As trocas de óleo, correia dentada e pneus só geram alertas quando há registro com periodicidade em km.
- O lembrete semanal de hodômetro é enviado por Web Push, às segundas-feiras às 08:00 no fuso cadastrado pelo navegador. Não há integração de lembretes de manutenção por WhatsApp; o envio de e-mail existente é usado para confirmação de conta e recuperação de senha.
- Para habilitar Web Push, configure VAPID no `api/.env`:

```dotenv
VAPID_PUBLIC_KEY=<chave pública VAPID>
VAPID_PRIVATE_KEY=<chave privada VAPID ou caminho do arquivo PEM>
VAPID_CLAIMS_EMAIL=mailto:seu-email@dominio.com
LEMBRETE_KM_HORA=08:00
LEMBRETE_KM_AGENDADOR_ATIVO=1
```

Com `api` como diretório atual, gere o par com `vapid --gen`; obtenha a chave pública correspondente com `vapid --applicationServerKey --private-key <arquivo.pem>`. Mantenha o PEM privado somente no servidor e use o caminho dele em `VAPID_PRIVATE_KEY`. Reinicie a API e, no painel, abra **Notificações** e ative o lembrete. O fuso horário é detectado no navegador na inscrição; o envio ocorre às 08:00 de cada segunda-feira local. Push exige permissão do navegador e HTTPS (localhost é aceito para desenvolvimento). O processo da API precisa permanecer ativo para executar o agendamento.

As alterações do esquema são aditivas e executadas na inicialização; os registros existentes não são apagados. Manutenções podem ter data e quilometragem anteriores, sem reduzir o hodômetro atual. O histórico de abastecimentos e leituras é persistido por veículo.

## Recursos não implementados ou não limitados por plano

- OCR do CRLV: não implementado; o usuário pode anexar o arquivo sem leitura automática.
- Exportação PDF, lembretes de manutenção por e-mail/WhatsApp, gestão de vários motoristas e suporte prioritário não têm implementação correspondente identificada no código atual.
- Os recursos descritos nos cards de planos, além do limite de veículos, não são aplicados como permissões por nível de assinatura.
- Pagamentos reais dependem da configuração do Asaas, de preços definidos e do webhook. Sem `ASAAS_API_KEY`, o sistema usa o fallback simulado descrito acima.

## Admin
- `GET /admin/painel` e `PUT /admin/configuracoes`: só para e-mails listados em `ADMIN_EMAILS`. Tela: `Frontend-Painel/html/admin.html`.

## Assistente Gemini com Google Search
- Gere uma chave nova no [Google AI Studio](https://aistudio.google.com/apikey) e configure `GEMINI_API_KEY` no arquivo `api/.env`. Não reutilize a chave antiga que foi exposta anteriormente.
- O modelo padrão é `gemini-4-hydrogen`; ele pode ser alterado na tela Admin.
- Perguntas sobre registros do app usam o banco; especificações como pressão dos pneus e compatibilidade de peças devem usar Google Search. Para respostas vazias, o backend registra o motivo informado pelo Gemini e retorna erro em vez de uma resposta de sucesso enganosa.
- A Grounding com Google Search exige um projeto Gemini API com faturamento ativo. Consulte os [preços e limites atuais](https://ai.google.dev/gemini-api/docs/pricing) antes de habilitá-la.
- Reinicie a API depois de alterar o `.env`. A chave é usada somente no backend e não deve ser colocada no frontend ou enviada ao Git.
- Quando a busca for usada, o chat apresenta fontes e as sugestões de pesquisa do Google junto com a resposta. Fontes e sugestões não são armazenadas no histórico local do navegador.
