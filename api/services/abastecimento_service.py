import math
from datetime import date

from flask_jwt_extended import get_jwt_identity
from sqlalchemy import select

from database import Abastecimento, LeituraQuilometragem, Veiculo, db
from database.models.abastecimento import TIPOS_COMBUSTIVEL_VALIDOS


def _veiculo_do_usuario(veiculo_id):
    usuario_id = int(get_jwt_identity())
    return db.session.execute(
        select(Veiculo).where(Veiculo.id == veiculo_id, Veiculo.usuario_id == usuario_id)
    ).scalar_one_or_none()


def abastecimentos_listar(veiculo_id):
    if not _veiculo_do_usuario(veiculo_id):
        return {"error": "Veículo não encontrado"}, 404
    itens = db.session.execute(
        select(Abastecimento)
        .where(Abastecimento.veiculo_id == veiculo_id)
        .order_by(Abastecimento.data_abastecimento.desc(), Abastecimento.id.desc())
    ).scalars().all()
    return {"abastecimentos": [_abastecimento_json(item) for item in itens]}, 200


def abastecimento_criar(veiculo_id, dados):
    if not isinstance(dados, dict):
        return {"error": "Dados do abastecimento inválidos"}, 400
    veiculo = _veiculo_do_usuario(veiculo_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    if isinstance(dados.get("quantidade_litros"), bool) or isinstance(dados.get("valor"), bool):
        return {"error": "Informe data, quantidade de litros e valor válidos"}, 400
    try:
        data = date.fromisoformat(dados["data_abastecimento"])
        litros = float(dados["quantidade_litros"])
        valor = float(dados["valor"])
    except (TypeError, ValueError, KeyError):
        return {"error": "Informe data, quantidade de litros e valor válidos"}, 400

    combustivel = str(dados.get("tipo_combustivel", "")).strip().lower()
    if data > date.today():
        return {"error": "A data do abastecimento não pode estar no futuro"}, 400
    if not math.isfinite(litros) or not math.isfinite(valor) or litros <= 0 or valor < 0:
        return {"error": "A quantidade deve ser maior que zero e o valor não pode ser negativo"}, 400
    if combustivel not in TIPOS_COMBUSTIVEL_VALIDOS:
        return {"error": "Tipo de combustível deve ser álcool ou gasolina"}, 400

    item = Abastecimento(
        veiculo_id=veiculo_id,
        data_abastecimento=data,
        quantidade_litros=litros,
        tipo_combustivel=combustivel,
        valor=valor,
    )
    db.session.add(item)
    db.session.commit()
    return {"msg": "Abastecimento registrado", "abastecimento": _abastecimento_json(item)}, 201


def quilometragem_listar(veiculo_id):
    if not _veiculo_do_usuario(veiculo_id):
        return {"error": "Veículo não encontrado"}, 404
    itens = db.session.execute(
        select(LeituraQuilometragem)
        .where(LeituraQuilometragem.veiculo_id == veiculo_id)
        .order_by(LeituraQuilometragem.data_leitura.desc(), LeituraQuilometragem.id.desc())
    ).scalars().all()
    return {
        "leituras": [
            {"id": item.id, "km": item.km, "data": item.data_leitura.isoformat(), "origem": item.origem}
            for item in itens
        ]
    }, 200


def quilometragem_atualizar(veiculo_id, dados):
    if not isinstance(dados, dict):
        return {"error": "Dados da quilometragem inválidos"}, 400
    veiculo = _veiculo_do_usuario(veiculo_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404
    if isinstance(dados.get("km"), bool):
        return {"error": "Informe uma quilometragem válida"}, 400
    try:
        km = float(dados["km"])
    except (TypeError, ValueError, KeyError):
        return {"error": "Informe uma quilometragem válida"}, 400
    if not math.isfinite(km) or km < 0:
        return {"error": "A quilometragem não pode ser negativa"}, 400
    if veiculo.km_atual is not None and km < veiculo.km_atual:
        return {"error": "A quilometragem informada não pode ser menor que a atual"}, 400

    hoje = date.today()
    veiculo.km_atual = km
    db.session.add(LeituraQuilometragem(
        veiculo_id=veiculo_id,
        km=km,
        data_leitura=hoje,
        origem="atualizacao",
    ))
    db.session.commit()
    return {"msg": "Quilometragem atualizada", "km_atual": km, "data": hoje.isoformat()}, 200


def _abastecimento_json(item):
    return {
        "id": item.id,
        "veiculo_id": item.veiculo_id,
        "data_abastecimento": item.data_abastecimento.isoformat(),
        "quantidade_litros": float(item.quantidade_litros),
        "tipo_combustivel": item.tipo_combustivel,
        "valor": float(item.valor),
    }
