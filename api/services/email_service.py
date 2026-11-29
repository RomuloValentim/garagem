# Aqui ficam os TEXTOS dos e-mails. Quem realmente envia é o email_service_2.py
from flask import current_app
from utils import gerar_token
from services.email_service_2 import enviar_email


# e-mail com o link pra confirmar a conta
def enviar_email_confirmacao(usuario):

    token = gerar_token(usuario.email, salt="confirmar-email") # salt identificador

    front_url = current_app.config.get("FRONTEND_URL")

    # o link abre a página do front, que lê o ?token= e chama a API pra confirmar
    link = f"{front_url}/templates/confirmar-email/?token={token}"

    corpo = f"""Olá, {usuario.nome}!

    Clique no link abaixo para confirmar seu e-mail:

    {link}

    Esse link expira em 1 hora.

    Se você não criou uma conta, ignore este e-mail.
    """

    enviar_email(
        destinatario=usuario.email,
        assunto="Confirme seu e-mail",
        corpo=corpo
    )

    
# e-mail com o código de recuperação de senha (a pessoa copia e cola na tela)
def enviar_email_recuperacao(usuario):
    token = gerar_token(usuario.email, salt="recuperar-senha")

    corpo = f"""Olá, {usuario.nome}!

    Copie o código abaixo e cole na página de recuperação de senha para criar uma nova senha:
    {token}

    {current_app.config.get("FRONTEND_URL")}/templates/recuperar-senha/

    Esse token expira em 1 hora.

    Se você não solicitou isso, ignore este e-mail.
    """

    enviar_email(
        destinatario=usuario.email,
        assunto="Recuperação de senha",
        corpo=corpo
    )

