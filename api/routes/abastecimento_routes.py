from flask import jsonify, request
from flask_jwt_extended import jwt_required

from routes import veiculo_bp
from services.abastecimento_service import (
    abastecimento_criar,
    abastecimentos_listar,
    quilometragem_atualizar,
    quilometragem_listar,
)


@veiculo_bp.route("/<int:veiculo_id>/abastecimentos", methods=["GET"])
@jwt_required()
def listar_abastecimentos(veiculo_id):
    resposta, status = abastecimentos_listar(veiculo_id)
    return jsonify(resposta), status


@veiculo_bp.route("/<int:veiculo_id>/abastecimentos", methods=["POST"])
@jwt_required()
def cadastrar_abastecimento(veiculo_id):
    resposta, status = abastecimento_criar(veiculo_id, request.get_json(silent=True) or {})
    return jsonify(resposta), status


@veiculo_bp.route("/<int:veiculo_id>/quilometragem", methods=["GET"])
@jwt_required()
def listar_quilometragem(veiculo_id):
    resposta, status = quilometragem_listar(veiculo_id)
    return jsonify(resposta), status


@veiculo_bp.route("/<int:veiculo_id>/quilometragem", methods=["POST"])
@jwt_required()
def atualizar_quilometragem(veiculo_id):
    resposta, status = quilometragem_atualizar(veiculo_id, request.get_json(silent=True) or {})
    return jsonify(resposta), status
