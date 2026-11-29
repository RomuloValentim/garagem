from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db, Usuario
from routes import pagamento_bp
from services.asaas_service import criar_cobranca, processar_webhook, pagamentos_do_usuario


@pagamento_bp.route("/asaas/cobranca", methods=["POST"])
@jwt_required()
def cobranca_asaas():
    """Usuário logado pede a cobrança de um plano. Body: {"plano": "basico", "cpf_cnpj": "..."}"""
    dados = request.get_json(silent=True) or {}
    usuario = db.session.get(Usuario, int(get_jwt_identity()))
    resposta, status = criar_cobranca(usuario, dados.get("plano"), dados.get("cpf_cnpj"))
    return jsonify(resposta), status


@pagamento_bp.route("/asaas/webhook", methods=["POST"])
def webhook_asaas():
    """Quem chama aqui é o servidor do Asaas, não o navegador. Por isso não tem JWT:
    a segurança vem do token no header 'asaas-access-token' (conferido dentro do service)."""
    resposta, status = processar_webhook(
        request.headers.get("asaas-access-token"),
        request.get_json(silent=True) or {},
    )
    return jsonify(resposta), status


@pagamento_bp.route("/meus", methods=["GET"])
@jwt_required()
def meus_pagamentos():
    usuario = db.session.get(Usuario, int(get_jwt_identity()))
    resposta, status = pagamentos_do_usuario(usuario)
    return jsonify(resposta), status
