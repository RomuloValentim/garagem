from functools import wraps

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db, Usuario
from routes import admin_bp
from services import config_service
from services.admin_service import eh_admin, painel


def admin_required(funcao):
    """Decorator: só deixa passar quem está logado E é admin. Os outros recebem 403."""
    @wraps(funcao)
    def verificar(*args, **kwargs):
        usuario = db.session.get(Usuario, int(get_jwt_identity()))
        if not eh_admin(usuario):
            return jsonify({"error": "Acesso restrito a administradores"}), 403
        return funcao(*args, **kwargs)
    # o jwt_required entra por fora: primeiro confere o login, depois o admin
    return jwt_required()(verificar)


@admin_bp.route("/eu", methods=["GET"])
@jwt_required()
def sou_admin():
    """Qualquer usuário logado pode perguntar 'eu sou admin?'. O front usa isso pra mostrar o item de menu."""
    usuario = db.session.get(Usuario, int(get_jwt_identity()))
    return jsonify({"admin": eh_admin(usuario)}), 200


@admin_bp.route("/painel", methods=["GET"])
@admin_required
def admin_painel():
    resposta, status = painel()
    return jsonify(resposta), status


@admin_bp.route("/configuracoes", methods=["PUT"])
@admin_required
def admin_salvar_configuracoes():
    resposta, status = config_service.salvar(request.get_json(silent=True) or {})
    return jsonify(resposta), status
