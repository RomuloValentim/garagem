# Rotas da API. Cada Blueprint é um "grupo de rotas" com o mesmo prefixo de URL.
# As rotas só recebem a requisição, chamam o controller e devolvem JSON (jsonify) + status.
from flask import Blueprint

# /auth: cadastro, login, confirmar e-mail, recuperar senha
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
# /veiculos: veículos, impostos, pneus, sinistros, relatório e uploads
veiculo_bp = Blueprint("veiculo", __name__, url_prefix="/veiculos")
# /manutencoes
manutencao_bp = Blueprint("manutencao", __name__, url_prefix="/manutencoes")
# /perfil
perfil_bp = Blueprint("perfil", __name__, url_prefix="/perfil")
# /planos
plano_bp = Blueprint("plano", __name__, url_prefix="/planos")
# /notificacoes: alertas do veículo
notificacao_bp = Blueprint("notificacao", __name__, url_prefix="/notificacoes")
# /chat: assistente com IA (Gemini)
chat_bp = Blueprint("chat", __name__, url_prefix="/chat")
# /pagamentos: integração com o Asaas (cobrança e webhook)
pagamento_bp = Blueprint("pagamento", __name__, url_prefix="/pagamentos")
# /admin: métricas e configurações (só pra administradores)
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# os imports ficam NO FINAL de propósito: cada arquivo usa os blueprints criados acima
from . import auth_routes
from . import veiculo_routes
from . import abastecimento_routes
from . import manutencao_routes
from . import perfil_routes
from . import plano_routes
from . import notificacao_routes
from . import chat_routes
from . import pagamento_routes
from . import admin_routes
