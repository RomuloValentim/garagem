# Rota do chatbot
from flask import request, jsonify
from flask_jwt_extended import jwt_required
from routes import chat_bp
from services.chat_service import chat_responder


# POST /chat  body: {veiculo_id, mensagem, historico}
@chat_bp.route("", methods=["POST"])
@jwt_required()
def conversar():
    resposta, status = chat_responder(request.get_json(silent=True) or {})
    return jsonify(resposta), status
