import os
import mimetypes

from flask import Flask, jsonify, redirect, request, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from werkzeug.utils import safe_join

from database import db
from database.migrations import atualizar_esquema_existente
from utils import mail
from config import DesenvolvimentoConfig, ProducaoConfig
from services.auth_service import token_de_usuario_sem_email_confirmado
from services.notificacao_service import iniciar_agendador_lembrete
from routes import (
    auth_bp, veiculo_bp, manutencao_bp, perfil_bp, plano_bp,
    notificacao_bp, chat_bp, pagamento_bp, admin_bp,
)

# o Python nem sempre conhece a extensão .webmanifest (usada pelo PWA), então ensino aqui
mimetypes.add_type("application/manifest+json", ".webmanifest")


def create_app():
    """Cria e configura a aplicação Flask (padrão 'application factory')."""
    app = Flask(__name__)

    # escolhe a configuração pelo ENV: "production" usa a de produção, qualquer outro valor usa a de desenvolvimento
    ambiente = os.getenv("ENV", "local")
    app.config.from_object(ProducaoConfig if ambiente == "production" else DesenvolvimentoConfig)

    # liga as extensões na aplicação
    db.init_app(app)
    mail.init_app(app)
    jwt = JWTManager(app)

    # O token também passa por esta checagem, inclusive se foi emitido antes da mudança.
    @jwt.token_in_blocklist_loader
    def bloquear_token_sem_email_confirmado(jwt_header, jwt_payload):
        return token_de_usuario_sem_email_confirmado(jwt_payload)

    @jwt.revoked_token_loader
    def token_revogado(jwt_header, jwt_payload):
        return jsonify({"error": "Confirme seu e-mail antes de entrar"}), 401

    CORS(app, origins=app.config["CORS_ORIGINS"])

    # garante que a pasta de uploads existe
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # registra os grupos de rotas (blueprints)
    app.register_blueprint(auth_bp)
    app.register_blueprint(veiculo_bp)
    app.register_blueprint(manutencao_bp)
    app.register_blueprint(perfil_bp)
    app.register_blueprint(plano_bp)
    app.register_blueprint(notificacao_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(pagamento_bp)
    app.register_blueprint(admin_bp)

    # Em desenvolvimento a própria API entrega o front-end (pasta Frontend-Painel),
    # então tudo abre em http://127.0.0.1:5000 sem precisar de outro servidor.
    front = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Frontend-Painel"))

    @app.get("/")
    def raiz():
        return redirect("/templates/login/")

    @app.get("/<path:caminho>")
    def frontend(caminho):
        # safe_join impede que alguém use "../" pra ler arquivos fora da pasta do front
        destino = safe_join(front, caminho)
        if destino and os.path.isdir(destino):
            # pasta sem "/" no final: redireciona, senão os links relativos (css, js) quebram
            if not request.path.endswith("/"):
                return redirect("/" + caminho + "/")
            caminho = caminho + "/index.html"
            destino = safe_join(front, caminho)
        if destino and os.path.isfile(destino):
            resp = send_from_directory(front, caminho)
            # o service worker e o manifest não podem ficar em cache, senão as atualizações demoram a chegar
            if caminho in ("sw.js", "manifest.webmanifest"):
                resp.headers["Cache-Control"] = "no-cache"
            return resp
        # navegador pedindo uma página que não existe: mostra a 404 bonitinha
        if "text/html" in request.headers.get("Accept", "") and os.path.isfile(os.path.join(front, "404.html")):
            return send_from_directory(front, "404.html"), 404
        return jsonify({"error": "Rota não encontrada"}), 404

    # respostas de erro sempre em JSON, no mesmo formato {"error": "..."}
    @app.errorhandler(404)
    def nao_encontrado(e):
        return jsonify({"error": "Rota não encontrada"}), 404

    @app.errorhandler(500)
    def erro_interno(e):
        return jsonify({"error": "Erro interno no servidor"}), 500

    # cria as tabelas que ainda não existem (inclusive as novas: pagamentos, configuracoes e chat_uso)
    with app.app_context():
        db.create_all()
        atualizar_esquema_existente()

    iniciar_agendador_lembrete(app)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False))
