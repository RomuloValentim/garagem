import os
from datetime import timedelta
from dotenv import load_dotenv

# carrega as variáveis do arquivo .env (se ele existir) para o os.getenv conseguir enxergar
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


def _lista(valor, padrao=()):
    """Transforma 'a@x.com, b@y.com' em ['a@x.com', 'b@y.com'] (ignora espaços e itens vazios)."""
    itens = [x.strip() for x in (valor or "").split(",") if x.strip()]
    return itens or list(padrao)


def _url_banco(url):
    # O SQLAlchemy precisa do driver psycopg indicado na URL do PostgreSQL.
    if not url:
        return url
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Config:
    """Configurações comuns aos dois ambientes (desenvolvimento e produção)."""
    ENV = os.getenv("ENV", "local")

    KEY_API = os.getenv("KEY_API")  # chave que assina os tokens de e-mail (confirmar e-mail / recuperar senha)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")        # chave que assina o login (JWT)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)       # depois de 1h o usuário precisa entrar de novo

    # --- e-mail ---
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_USERNAME") or "no-reply@localhost"
    GMAIL_CLIENT_ID = os.getenv("GMAIL_CLIENT_ID")
    GMAIL_CLIENT_SECRET = os.getenv("GMAIL_CLIENT_SECRET")
    GMAIL_REFRESH_TOKEN = os.getenv("GMAIL_REFRESH_TOKEN")
    GMAIL_SENDER = os.getenv("GMAIL_SENDER") or MAIL_USERNAME

    # --- assistente (Gemini). A chave fica só no servidor, nunca no front ---
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")
    VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY")
    VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY")
    VAPID_CLAIMS_EMAIL = os.getenv("VAPID_CLAIMS_EMAIL", "mailto:admin@localhost")
    LEMBRETE_KM_HORA = os.getenv("LEMBRETE_KM_HORA", "08:00")
    LEMBRETE_KM_AGENDADOR_ATIVO = os.getenv("LEMBRETE_KM_AGENDADOR_ATIVO", "1") == "1"
    CHAT_LIMITE_MIN = os.getenv("CHAT_LIMITE_MIN", "10")    # perguntas por minuto, por usuário
    CHAT_LIMITE_DIA = os.getenv("CHAT_LIMITE_DIA", "100")   # perguntas por dia, por usuário
    CHAT_ATIVO = os.getenv("CHAT_ATIVO", "1")               # "0" desliga o assistente

    # --- pagamentos (Asaas) ---
    ASAAS_API_KEY = os.getenv("ASAAS_API_KEY")
    ASAAS_AMBIENTE = os.getenv("ASAAS_AMBIENTE", "sandbox")   # sandbox (testes) ou producao
    ASAAS_WEBHOOK_TOKEN = os.getenv("ASAAS_WEBHOOK_TOKEN")    # o Asaas manda esse token no header do webhook
    # preços mensais dos planos (o admin pode mudar pela tela; aqui é só o valor inicial)
    PRECO_BASICO = os.getenv("PRECO_BASICO", "0")
    PRECO_PLUS = os.getenv("PRECO_PLUS", "0")
    PRECO_PREMIUM = os.getenv("PRECO_PREMIUM", "0")

    # --- administração: e-mails (separados por vírgula) que podem abrir a página de Admin ---
    ADMIN_EMAILS = [e.lower() for e in _lista(os.getenv("ADMIN_EMAILS"))]

    # --- endereços ---
    APP_URL = os.getenv("APP_URL", "http://localhost:5000").rstrip("/")
    FRONTEND_URL = os.getenv("FRONTEND_URL", APP_URL).rstrip("/")
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # uploads de até 10 MB


class DesenvolvimentoConfig(Config):
    """Ambiente local: valores padrão pra rodar sem configurar nada."""
    DEBUG = True
    # se não tiver chave no .env, uso uma de desenvolvimento (NUNCA fazer isso em produção)
    KEY_API = os.getenv("KEY_API") or "dev-key-api-troque"
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or "dev-jwt-secret-troque-por-algo-longo-123456"
    # sem DATABASE_URL usa o arquivo SQLite api/dev.db (o Flask cria sozinho na primeira vez)
    SQLALCHEMY_DATABASE_URI = _url_banco(os.getenv("DATABASE_URL")) or (
        "sqlite:///" + os.path.join(os.path.dirname(__file__), "dev.db")
    )
    # sites que podem chamar a API pelo navegador (CORS)
    CORS_ORIGINS = _lista(os.getenv("CORS_ORIGINS")) + [
        "http://localhost:5000", "http://127.0.0.1:5000",
        "http://localhost:5500", "http://127.0.0.1:5500",
        "http://localhost:8000", "http://127.0.0.1:8000",
        "http://localhost:3000", "http://127.0.0.1:3000",
    ]
    MAIL_SUPPRESS_SEND = False


class ProducaoConfig(Config):
    """Ambiente de produção: tudo vem do .env / variáveis do servidor, sem valores padrão perigosos."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _url_banco(os.getenv("DATABASE_URL"))
    CORS_ORIGINS = _lista(os.getenv("CORS_ORIGINS"), [Config.FRONTEND_URL])
    MAIL_SUPPRESS_SEND = False
