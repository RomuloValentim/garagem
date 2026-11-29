# Rotas de planos
from flask import request, jsonify
from flask_jwt_extended import jwt_required
from routes import plano_bp
from controllers import planos_lista, plano_status, plano_atualizar


# GET /planos: pública, a tela de planos usa pra listar
@plano_bp.route("", methods=["GET"])
def listar_planos():
    resposta, status = planos_lista()
    return jsonify(resposta), status


# GET /planos/status: plano atual e dias de teste restantes
@plano_bp.route("/status", methods=["GET"])
@jwt_required()
def status():
    resposta, status_code = plano_status()
    return jsonify(resposta), status_code


# POST /planos/upgrade: com Asaas devolve o link de pagamento; sem Asaas troca o plano direto (modo teste)
@plano_bp.route("/upgrade", methods=["POST"])
@jwt_required()
def upgrade_plano():
    dados = request.get_json(silent=True) or {}
    resposta, status = plano_atualizar(dados)
    return jsonify(resposta), status
