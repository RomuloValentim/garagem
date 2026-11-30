# Regras de negócio do login/cadastro. As rotas só chamam estas funções e devolvem o resultado.
# Padrão do projeto: toda função devolve (dicionário, status_http).
from database import db, Usuario
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from flask_jwt_extended import create_access_token
from datetime import datetime
from utils import gerar_senha_hash, verificar_senha_hash, gerar_token, validar_token
from services.email_service import enviar_email_confirmacao, enviar_email_recuperacao


# cria a conta. A senha vira hash antes de ir pro banco e já registro o aceite da LGPD
def cadastrar_usuario(nome, email, senha):
    usuario = Usuario(nome=nome, email=email, senha=gerar_senha_hash(senha), lgpd_aceite_em=datetime.utcnow())

    try:
        db.session.add(usuario)
        db.session.commit()
    # e-mail é único no banco; se já existe, o banco reclama e eu devolvo 409 (conflito)
    except IntegrityError:
        db.session.rollback()
        return {"error": "Esse e-mail já está cadastrado"}, 409

    # manda o link de confirmação (em desenvolvimento aparece no terminal)
    enviar_email_confirmacao(usuario)

    return {"msg": "Usuário cadastrado! Verifique seu e-mail para confirmar a conta."}, 201


# confere e-mail e senha e, se estiver certo, devolve o token JWT
def autenticar_usuario(email, senha):
    usuario = db.session.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none()

    # a mensagem é a mesma pra e-mail errado e senha errada, pra não dar pista pra quem tenta invadir
    if not usuario or not verificar_senha_hash(usuario.senha, senha):
        return {"error": "E-mail ou senha inválidos"}, 401

    if not usuario.ativo:
        return {"error": "Essa conta está desativada"}, 403

    # Só libero o acesso depois que a pessoa confirma o e-mail.
    if not usuario.verificado:
        return {"error": "Confirme seu e-mail antes de entrar"}, 403

    # o token guarda só o id do usuário (como texto); o front manda ele em cada requisição
    token = create_access_token(identity=str(usuario.id))

    return {
        "msg": "Login realizado com sucesso!",
        "token": token,
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "verificado": usuario.verificado,
        },
    }, 200


# Tokens antigos também são conferidos, para ninguém continuar usando a conta sem confirmar o e-mail.
def token_de_usuario_sem_email_confirmado(jwt_payload):
    try:
        usuario_id = int(jwt_payload["sub"])
    except (KeyError, TypeError, ValueError):
        return True

    usuario = db.session.get(Usuario, usuario_id)
    return usuario is None or not usuario.verificado


# o link do e-mail traz um token assinado; se for válido, marco o usuário como verificado
def confirmar_email_usuario(token):
    email = validar_token(token, salt="confirmar-email")

    if not email:
        return {"error": "Token inválido ou expirado"}, 400

    usuario = db.session.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none()

    if not usuario:
        return {"error": "Usuário não encontrado"}, 404

    if usuario.verificado:
        return {"msg": "E-mail já estava confirmado"}, 200

    usuario.verificado = True
    db.session.commit()

    return {"msg": "E-mail confirmado com sucesso!"}, 200


# pede a recuperação: manda um código por e-mail
def solicitar_recuperacao_senha(email):
    usuario = db.session.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none()

    # Não revela se o e-mail existe na base ou não (evita que alguém descubra
    # quais e-mails estão cadastrados só testando o endpoint de recuperação).
    if usuario:
        enviar_email_recuperacao(usuario)

    return {"msg": "Se esse e-mail estiver cadastrado, enviamos as instruções de recuperação."}, 200


# troca a senha usando o código que foi enviado por e-mail (vale por 1 hora)
def redefinir_senha(token, nova_senha):
    email = validar_token(token, salt="recuperar-senha")

    if not email:
        return {"error": "Token inválido ou expirado"}, 400

    usuario = db.session.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none()

    if not usuario:
        return {"error": "Usuário não encontrado"}, 404

    usuario.senha = gerar_senha_hash(nova_senha)
    db.session.commit()

    return {"msg": "Senha redefinida com sucesso!"}, 200
