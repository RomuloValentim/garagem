# Controller das manutenções
from services import (
    manutencao_criar,
    manutencoes_listar,
    manutencao_encontrar,
    manutencao_atualizar_dados,
    manutencao_deletar,
)
from validators import validar_dados_manutencao
from validators.exceptions import ValidationError


# o controller valida os dados (validators); se estiver errado já devolve o erro, senão passa pro service
def manutencao_dados(dados):
    try:
        validar_dados_manutencao(dados)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return manutencao_criar(dados)


# lista (pode filtrar por veículo)
def manutencoes_lista(veiculo_id=None, categoria=None):
    return manutencoes_listar(veiculo_id, categoria)


# busca uma manutenção
def manutencao_buscar(manutencao_id):
    return manutencao_encontrar(manutencao_id)


# edição parcial (só o que veio no body)
def manutencao_atualizar(manutencao_id, dados):
    try:
        validar_dados_manutencao(dados, parcial=True)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return manutencao_atualizar_dados(manutencao_id, dados)


# exclui a manutenção
def manutencao_remover(manutencao_id):
    return manutencao_deletar(manutencao_id)
