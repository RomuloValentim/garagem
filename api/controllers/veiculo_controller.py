# Controller dos veículos (e dos comprovantes de impostos)
from services import (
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
from validators import validar_dados_veiculo, validar_dados_impostos
from validators.exceptions import ValidationError


# cadastro: valida todos os campos obrigatórios
def veiculo_dados(dados):
    try:
        validar_dados_veiculo(dados)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return veiculo_criar(dados)


# lista os veículos do usuário
def veiculos_lista():
    return veiculos_listar()


# busca um veículo
def veiculo_buscar(veiculo_id):
    return veiculo_encontrar(veiculo_id)


# edição: parcial=True porque não precisa mandar todos os campos
def veiculo_atualizar(veiculo_id, dados):
    try:
        validar_dados_veiculo(dados, parcial=True)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return veiculo_atualizar_dados(veiculo_id, dados)


# valida os dados de IPVA/licenciamento
def veiculo_atualizar_impostos_dados(veiculo_id, dados):
    try:
        validar_dados_impostos(dados)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return veiculo_atualizar_impostos(veiculo_id, dados)


# remove o veículo
def veiculo_remover(veiculo_id):
    return veiculo_deletar(veiculo_id)


# precisa ter vindo um arquivo antes de salvar o CRLV
def veiculo_enviar_crlv(veiculo_id, arquivo):
    if not arquivo:
        return {"error": "Nenhum arquivo enviado"}, 400
    return veiculo_upload_crlv(veiculo_id, arquivo)


# precisa ter vindo um arquivo na requisição
def veiculo_enviar_comprovante(veiculo_id, tipo_imposto, arquivo):
    if not arquivo:
        return {"error": "Nenhum arquivo enviado"}, 400
    return veiculo_upload_comprovante(veiculo_id, tipo_imposto, arquivo)


# pega o caminho do comprovante pra rota devolver o arquivo
def veiculo_buscar_comprovante_caminho(veiculo_id, tipo_imposto):
    return veiculo_comprovante_caminho(veiculo_id, tipo_imposto)
