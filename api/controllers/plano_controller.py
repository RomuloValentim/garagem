# Controller dos planos
from services import listar_planos, fazer_upgrade, status_plano
from database import db, Usuario
from flask_jwt_extended import get_jwt_identity


# lista os planos com preço (rota pública)
def planos_lista():
    return listar_planos()


# situação do plano do usuário logado
def plano_status():
    usuario_id = int(get_jwt_identity())
    usuario = db.session.get(Usuario, usuario_id)
    return status_plano(usuario)


# troca de plano: confere se o plano veio no body e repassa
def plano_atualizar(dados):
    if not dados.get("plano"):
        return {"error": "Informe o plano desejado"}, 400

    usuario_id = int(get_jwt_identity())
    usuario = db.session.get(Usuario, usuario_id)

    # passo o body inteiro porque, com o Asaas ligado, ele também traz o cpf_cnpj do pagador
    return fazer_upgrade(usuario, dados["plano"], dados)
