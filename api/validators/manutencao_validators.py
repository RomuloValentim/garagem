from datetime import date

from .common_validators import validar_campos_obrigatorios, validar_string, validar_numero
from .exceptions import ValidationError
from database import POSICOES_VALIDAS
from database.models.manutencao import TIPOS_PROGRAMADOS


# parcial=True é pra edição (PUT), quando não precisa mandar tudo de novo
def validar_dados_manutencao(dados, parcial=False):
    campos_obrigatorios = ["veiculo_id", "tipo_manutencao", "km_manutencao"]

    if not parcial:
        validar_campos_obrigatorios(dados, campos_obrigatorios)

    if "veiculo_id" in dados:
        validar_numero(dados["veiculo_id"], "veiculo_id", tipo=int, minimo=1)

    if "tipo_manutencao" in dados:
        validar_string(dados["tipo_manutencao"], "tipo_manutencao", min_len=2, max_len=100)

    if "km_manutencao" in dados:
        validar_numero(dados["km_manutencao"], "km_manutencao", tipo=float, minimo=0)

    if "valor" in dados and dados["valor"] is not None:
        validar_numero(dados["valor"], "valor", tipo=float, minimo=0)

    if "oficina" in dados and dados["oficina"]:
        validar_string(dados["oficina"], "oficina", min_len=2, max_len=100)

    if "garantia_dias" in dados and dados["garantia_dias"] is not None:
        validar_numero(dados["garantia_dias"], "garantia_dias", tipo=int, minimo=0)

    if "data_manutencao" in dados and dados["data_manutencao"]:
        try:
            data = date.fromisoformat(dados["data_manutencao"])
        except (TypeError, ValueError):
            raise ValidationError("A data da manutenção deve estar no formato AAAA-MM-DD")
        if data > date.today():
            raise ValidationError("A data da manutenção não pode estar no futuro")

    if "programada_tipo" in dados:
        tipo = dados["programada_tipo"]
        if not isinstance(tipo, str) or tipo not in TIPOS_PROGRAMADOS:
            raise ValidationError("Tipo de manutenção programada inválido")
        obrigatorios = ["data_manutencao", "valor", "periodicidade_km"]
        if tipo == "oleo":
            obrigatorios.append("oleo_tipo")
        elif tipo == "correia":
            obrigatorios.append("oficina")
        elif tipo == "pneus":
            obrigatorios.append("local_compra")
        validar_campos_obrigatorios(dados, obrigatorios)
        validar_numero(dados["periodicidade_km"], "periodicidade_km", tipo=float, minimo=1)
        if "oleo_tipo" in dados:
            validar_string(dados["oleo_tipo"], "oleo_tipo", min_len=1, max_len=50)
        if "local_compra" in dados:
            validar_string(dados["local_compra"], "local_compra", min_len=1, max_len=150)
        if "oficina" in dados:
            validar_string(dados["oficina"], "oficina", min_len=1, max_len=100)
        for campo in (
            "filtro_ar_trocado",
            "filtro_oleo_trocado",
            "filtro_cabine_trocado",
            "filtro_combustivel_trocado",
        ):
            if campo in dados and not isinstance(dados[campo], bool):
                raise ValidationError(f"O campo '{campo}' deve ser verdadeiro ou falso")

    # "pneus" é a lista de posições trocadas (só faz sentido em troca de pneus)
    if "pneus" in dados and dados["pneus"]:
        if not isinstance(dados["pneus"], list):
            raise ValidationError("O campo 'pneus' deve ser uma lista de posições")
        for posicao in dados["pneus"]:
            if posicao not in POSICOES_VALIDAS:
                raise ValidationError(f"Posição de pneu inválida: '{posicao}'")
