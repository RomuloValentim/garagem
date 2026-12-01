# Reexporta as funções dos services, assim os controllers fazem só "from services import ..."
from .auth_service import (
    cadastrar_usuario,
    autenticar_usuario,
    confirmar_email_usuario,
    solicitar_recuperacao_senha,
    redefinir_senha,
)
from .email_service import enviar_email_confirmacao, enviar_email_recuperacao
from .veiculo_service import (
    veiculo_criar,
    veiculos_listar,
    veiculo_encontrar,
    veiculo_atualizar_dados,
    veiculo_atualizar_impostos,
    veiculo_deletar,
    veiculo_upload_crlv,
    veiculo_upload_comprovante,
    veiculo_comprovante_caminho,
)

from .email_service_2 import enviar_email

from .manutencao_service import (
    manutencao_criar,
    manutencoes_listar,
    manutencao_encontrar,
    manutencao_atualizar_dados,
    manutencao_deletar,
)
from .pneu_service import pneus_listar, pneu_atualizar
from .sinistro_service import (
    sinistro_criar,
    sinistros_listar,
    sinistro_deletar,
    sinistro_upload_foto,
    sinistro_upload_bo,
    sinistro_arquivo_caminho,
)
from .perfil_service import perfil_buscar, perfil_atualizar
from .relatorio_service import relatorio_gerar
from .plano_service import listar_planos, fazer_upgrade, status_plano
