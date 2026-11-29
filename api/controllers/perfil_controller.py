# Controller do perfil do motorista
from services import perfil_buscar, perfil_atualizar
from validators import validar_dados_perfil
from validators.exceptions import ValidationError


# mostra os dados do usuário logado
def perfil_dados():
    return perfil_buscar()


# valida os campos que vieram e atualiza
def perfil_atualizar_dados(dados):
    try:
        validar_dados_perfil(dados)
    except ValidationError as e:
        return {"error": e.message}, e.status_code

    return perfil_atualizar(dados)
