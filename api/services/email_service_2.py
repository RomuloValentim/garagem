import base64
import json
from email import policy
from email.message import EmailMessage
from urllib.parse import urlencode
import urllib.request

from flask import current_app
from flask_mail import Message
from utils import mail


def enviar_com_flask_mail(destinatario, assunto, corpo):
    # envio por SMTP (Gmail), usado só em desenvolvimento
    msg = Message(subject=assunto, recipients=[destinatario])
    msg.body = corpo
    mail.send(msg)


def enviar_com_gmail_api(destinatario, assunto, corpo):
    cfg = current_app.config
    client_id = cfg.get("GMAIL_CLIENT_ID")
    client_secret = cfg.get("GMAIL_CLIENT_SECRET")
    refresh_token = cfg.get("GMAIL_REFRESH_TOKEN")
    sender = cfg.get("GMAIL_SENDER") or cfg.get("MAIL_USERNAME")
    obrigatorias = {
        "GMAIL_CLIENT_ID": client_id,
        "GMAIL_CLIENT_SECRET": client_secret,
        "GMAIL_REFRESH_TOKEN": refresh_token,
        "GMAIL_SENDER ou MAIL_USERNAME": sender,
    }
    ausentes = [nome for nome, valor in obrigatorias.items() if not valor]
    if ausentes:
        raise RuntimeError(f"Configure as variáveis do Gmail: {', '.join(ausentes)}")

    token_request = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=urlencode({
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(token_request, timeout=10) as response:
        token_data = json.loads(response.read())

    access_token = token_data.get("access_token")
    if not access_token:
        raise RuntimeError("O Google não retornou um token de acesso para o Gmail")

    mensagem = EmailMessage()
    mensagem["From"] = sender
    mensagem["To"] = destinatario
    mensagem["Subject"] = assunto
    mensagem.set_content(corpo)
    raw = base64.urlsafe_b64encode(mensagem.as_bytes(policy=policy.SMTP)).decode("ascii").rstrip("=")

    gmail_request = urllib.request.Request(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        data=json.dumps({"raw": raw}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(gmail_request, timeout=10) as response:
        response.read()


def _registrar_no_log(destinatario, assunto, corpo):
    # Sem SMTP configurado o e-mail só aparece no terminal. Dá pra copiar o link dali e testar o fluxo.
    print(f"\n===== E-MAIL (não enviado: SMTP não configurado) =====\nPara: {destinatario}\nAssunto: {assunto}\n{corpo}\n=====================================================\n", flush=True)


def enviar_email(destinatario, assunto, corpo):
    """Usa Gmail API em produção, SMTP local se configurado ou log durante o desenvolvimento."""
    cfg = current_app.config
    try:
        if cfg["ENV"] == "production":
            enviar_com_gmail_api(destinatario, assunto, corpo)
        elif cfg.get("MAIL_USERNAME") and cfg.get("MAIL_PASSWORD"):
            enviar_com_flask_mail(destinatario, assunto, corpo)
        else:
            _registrar_no_log(destinatario, assunto, corpo)
    except Exception:
        # se o e-mail falhar eu não derrubo o cadastro; só registro o erro no log
        current_app.logger.exception("Falha ao enviar e-mail para %s", destinatario)
