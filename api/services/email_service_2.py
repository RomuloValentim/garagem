import json
import urllib.request
from flask import current_app
from flask_mail import Message
from utils import mail


def enviar_com_flask_mail(destinatario, assunto, corpo):
    # envio por SMTP (Gmail), usado só em desenvolvimento
    msg = Message(subject=assunto, recipients=[destinatario])
    msg.body = corpo
    mail.send(msg)


def enviar_com_resend(destinatario, assunto, corpo):
    # envio em produção pela API do Resend. Usei o urllib pra não precisar instalar mais uma biblioteca
    chave = current_app.config.get("RESEND_API_KEY")
    if not chave:
        raise RuntimeError("RESEND_API_KEY não configurada")

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps({
            "from": current_app.config["MAIL_FROM"],
            "to": [destinatario],
            "subject": assunto,
            "text": corpo,
        }).encode("utf-8"),
        headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=10).read()


def _registrar_no_log(destinatario, assunto, corpo):
    # Sem SMTP configurado o e-mail só aparece no terminal. Dá pra copiar o link dali e testar o fluxo.
    print(f"\n===== E-MAIL (não enviado: SMTP não configurado) =====\nPara: {destinatario}\nAssunto: {assunto}\n{corpo}\n=====================================================\n", flush=True)


def enviar_email(destinatario, assunto, corpo):
    """Escolhe sozinho como enviar: Resend (produção), SMTP (se tiver usuário e senha) ou só log."""
    cfg = current_app.config
    try:
        if cfg["ENV"] == "production":
            enviar_com_resend(destinatario, assunto, corpo)
        elif cfg.get("MAIL_USERNAME") and cfg.get("MAIL_PASSWORD"):
            enviar_com_flask_mail(destinatario, assunto, corpo)
        else:
            _registrar_no_log(destinatario, assunto, corpo)
    except Exception:
        # se o e-mail falhar eu não derrubo o cadastro; só registro o erro no log
        current_app.logger.exception("Falha ao enviar e-mail para %s", destinatario)
