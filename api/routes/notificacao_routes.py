# Rota das notificações
from flask import jsonify, request
from flask_jwt_extended import jwt_required
from routes import notificacao_bp
from services.notificacao_service import (
    notificacoes_listar,
    push_cancelar,
    push_chave_publica,
    push_inscrever,
)


# GET /notificacoes: alertas do usuário logado
@notificacao_bp.route("", methods=["GET"])
@jwt_required()
def listar_notificacoes():
    resposta, status = notificacoes_listar()
    return jsonify(resposta), status


@notificacao_bp.route("/push-chave", methods=["GET"])
@jwt_required()
def chave_push():
    resposta, status = push_chave_publica()
    return jsonify(resposta), status


@notificacao_bp.route("/push", methods=["POST"])
@jwt_required()
def inscrever_push():
    resposta, status = push_inscrever(request.get_json(silent=True) or {})
    return jsonify(resposta), status


@notificacao_bp.route("/push", methods=["DELETE"])
@jwt_required()
def cancelar_push():
    resposta, status = push_cancelar(request.get_json(silent=True) or {})
    return jsonify(resposta), status
