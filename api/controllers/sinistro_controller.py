# Controller dos sinistros (com upload de fotos e B.O.)
from services import (
    sinistro_criar,
    sinistros_listar,
    sinistro_deletar,
    sinistro_upload_foto,
    sinistro_upload_bo,
    sinistro_arquivo_caminho,
)
from validators import validar_dados_sinistro
from validators.exceptions import ValidationError


# o controller valida os dados (validators); se estiver errado já devolve o erro, senão passa pro service
def sinistro_dados(veiculo_id, dados):
    try:
        validar_dados_sinistro(dados)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return sinistro_criar(veiculo_id, dados)


# lista os sinistros do veículo
def sinistros_lista(veiculo_id):
    return sinistros_listar(veiculo_id)


# exclui o sinistro
def sinistro_remover(veiculo_id, sinistro_id):
    return sinistro_deletar(veiculo_id, sinistro_id)


# confere se veio arquivo antes de salvar a foto
def sinistro_enviar_foto(veiculo_id, sinistro_id, arquivo):
    if not arquivo:
        return {"error": "Nenhum arquivo enviado"}, 400
    return sinistro_upload_foto(veiculo_id, sinistro_id, arquivo)


# confere se veio arquivo antes de salvar o B.O.
def sinistro_enviar_bo(veiculo_id, sinistro_id, arquivo):
    if not arquivo:
        return {"error": "Nenhum arquivo enviado"}, 400
    return sinistro_upload_bo(veiculo_id, sinistro_id, arquivo)


# devolve o caminho do arquivo (foto ou B.O.) pra rota enviar
def sinistro_buscar_arquivo_caminho(veiculo_id, sinistro_id, tipo, foto_id=None):
    return sinistro_arquivo_caminho(veiculo_id, sinistro_id, tipo, foto_id)
