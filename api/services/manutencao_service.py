# Manutenções do veículo. Aqui mora a regra mais importante do sistema:
# ao registrar uma manutenção, o app atualiza sozinho o km, o óleo, a correia, o alinhamento e os pneus.
import unicodedata
from datetime import datetime
from database import db, Manutencao, Veiculo, Pneu, Usuario, LeituraQuilometragem
from database.models.manutencao import TIPOS_PROGRAMADOS
from sqlalchemy import select
from flask_jwt_extended import get_jwt_identity
from services.acesso_service import bloquear_se_trial_expirado


# tira acentos e deixa minúsculo ("Troca de Óleo" vira "troca de oleo"), pra eu achar palavras-chave sem erro
def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


# registra uma manutenção nova
def manutencao_criar(dados):
    usuario_id = int(get_jwt_identity())
    usuario = db.session.get(Usuario, usuario_id)

    # teste grátis vencido = não pode registrar nada novo (402)
    bloqueio = bloquear_se_trial_expirado(usuario)
    if bloqueio:
        return bloqueio

    # o veículo precisa existir E ser do usuário logado
    veiculo = db.session.execute(
        select(Veiculo).where(Veiculo.id == dados["veiculo_id"], Veiculo.usuario_id == usuario_id)
    ).scalar_one_or_none()

    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    km_manutencao = float(dados["km_manutencao"])

    tipo_programado = dados.get("programada_tipo")
    tipo = TIPOS_PROGRAMADOS.get(tipo_programado, dados["tipo_manutencao"])

    # monto o registro; se não informar oficina, salvo "Não informado"
    manutencao = Manutencao(
        veiculo_id=veiculo.id,
        tipo_manutencao=tipo,
        oficina=dados.get("oficina") or None,
        valor=float(dados.get("valor", 0) or 0),
        km_manutencao=km_manutencao,
        garantia_dias=int(dados["garantia_dias"]) if dados.get("garantia_dias") else None,
        data_manutencao=_parse_data(dados.get("data_manutencao")),
        programada_tipo=tipo_programado,
        oleo_tipo=dados.get("oleo_tipo"),
        filtro_ar_trocado=dados.get("filtro_ar_trocado"),
        filtro_oleo_trocado=dados.get("filtro_oleo_trocado"),
        filtro_cabine_trocado=dados.get("filtro_cabine_trocado"),
        filtro_combustivel_trocado=dados.get("filtro_combustivel_trocado"),
        periodicidade_km=float(dados["periodicidade_km"]) if dados.get("periodicidade_km") else None,
        local_compra=dados.get("local_compra"),
    )

    # Manutenção retroativa registra o km histórico, sem voltar o hodômetro atual.
    km_atual = veiculo.km_atual
    if km_atual is not None and km_manutencao > km_atual:
        veiculo.km_atual = km_manutencao

    db.session.add(LeituraQuilometragem(
        veiculo_id=veiculo.id,
        km=km_manutencao,
        data_leitura=manutencao.data_manutencao,
        origem="manutencao",
    ))

    tipo_normalizado = _sem_acento(tipo)

    # tipo com "alinhamento": o carro passa a constar como alinhado, com a data da manutenção
    if "alinhamento" in tipo_normalizado:
        veiculo.alinhamento_geral = "Alinhado"
        veiculo.alinhamento_data = manutencao.data_manutencao

    # se a manutenção trocou pneus, marco a data de troca nas posições escolhidas
    pneus_trocados = dados.get("pneus") or []
    if pneus_trocados:
        registros = db.session.execute(
            select(Pneu).where(Pneu.veiculo_id == veiculo.id, Pneu.posicao.in_(pneus_trocados))
        ).scalars().all()
        for pneu in registros:
            pneu.data_troca = manutencao.data_manutencao

    db.session.add(manutencao)
    db.session.commit()

    return {"msg": "Manutenção registrada!", "manutencao": _manutencao_para_json(manutencao)}, 201


# lista as manutenções do usuário (pode filtrar por veículo)
def manutencoes_listar(veiculo_id=None, categoria=None):
    usuario_id = int(get_jwt_identity())

    query = select(Manutencao).join(Veiculo).where(Veiculo.usuario_id == usuario_id)
    if veiculo_id:
        query = query.where(Manutencao.veiculo_id == veiculo_id)

    manutencoes = db.session.execute(
        query.order_by(Manutencao.data_manutencao.desc(), Manutencao.id.desc())
    ).scalars().all()
    if categoria == "programada":
        manutencoes = [m for m in manutencoes if m.tipo_programado]
    elif categoria == "outras":
        manutencoes = [m for m in manutencoes if not m.tipo_programado]

    return {"manutencoes": [_manutencao_para_json(m) for m in manutencoes]}, 200


# busca uma manutenção pelo id (só se for do usuário)
def manutencao_encontrar(manutencao_id):
    usuario_id = int(get_jwt_identity())

    manutencao = _buscar_manutencao(manutencao_id, usuario_id)
    if not manutencao:
        return {"error": "Manutenção não encontrada"}, 404

    return {"manutencao": _manutencao_para_json(manutencao)}, 200


# edição: mantém o veículo e o odômetro, mas permite corrigir os dados da manutenção
def manutencao_atualizar_dados(manutencao_id, dados):
    usuario_id = int(get_jwt_identity())

    manutencao = _buscar_manutencao(manutencao_id, usuario_id)
    if not manutencao:
        return {"error": "Manutenção não encontrada"}, 404

    if "tipo_manutencao" in dados:
        manutencao.tipo_manutencao = dados["tipo_manutencao"]

    if "oficina" in dados:
        manutencao.oficina = dados["oficina"]

    if "valor" in dados:
        manutencao.valor = float(dados["valor"])

    if "garantia_dias" in dados:
        manutencao.garantia_dias = int(dados["garantia_dias"]) if dados["garantia_dias"] else None

    if "data_manutencao" in dados:
        manutencao.data_manutencao = _parse_data(dados["data_manutencao"])

    if "programada_tipo" in dados:
        if dados["programada_tipo"] != "oleo":
            manutencao.oleo_tipo = None
            manutencao.filtro_ar_trocado = None
            manutencao.filtro_oleo_trocado = None
            manutencao.filtro_cabine_trocado = None
            manutencao.filtro_combustivel_trocado = None
        if dados["programada_tipo"] != "correia":
            manutencao.oficina = None
        if dados["programada_tipo"] != "pneus":
            manutencao.local_compra = None

    for campo in (
        "programada_tipo", "oleo_tipo", "filtro_ar_trocado",
        "filtro_oleo_trocado", "filtro_cabine_trocado",
        "filtro_combustivel_trocado", "periodicidade_km", "local_compra",
    ):
        if campo in dados:
            setattr(manutencao, campo, dados[campo])

    if manutencao.programada_tipo:
        manutencao.tipo_manutencao = TIPOS_PROGRAMADOS[manutencao.programada_tipo]

    db.session.commit()

    return {"msg": "Manutenção atualizada!", "manutencao": _manutencao_para_json(manutencao)}, 200


# apaga a manutenção (não desfaz as atualizações automáticas já feitas no veículo)
def manutencao_deletar(manutencao_id):
    usuario_id = int(get_jwt_identity())

    manutencao = _buscar_manutencao(manutencao_id, usuario_id)
    if not manutencao:
        return {"error": "Manutenção não encontrada"}, 404

    db.session.delete(manutencao)
    db.session.commit()

    return {"msg": "Manutenção removida!"}, 200


# apoio: acha a manutenção conferindo se o veículo dela é do usuário
def _buscar_manutencao(manutencao_id, usuario_id):
    return db.session.execute(
        select(Manutencao).join(Veiculo).where(Manutencao.id == manutencao_id, Veiculo.usuario_id == usuario_id)
    ).scalar_one_or_none()


# converte "AAAA-MM-DD" em data; sem data, usa hoje
def _parse_data(data_str):
    if not data_str:
        return datetime.now().date()
    return datetime.strptime(data_str, "%Y-%m-%d").date()


# monta o dicionário da manutenção pro front
def _manutencao_para_json(m):
    return {
        "id": m.id,
        "veiculo_id": m.veiculo_id,
        "tipo_manutencao": m.tipo_manutencao,
        "oficina": m.oficina,
        "valor": float(m.valor) if m.valor is not None else 0,
        "km_manutencao": m.km_manutencao,
        "garantia_dias": m.garantia_dias,
        "data_manutencao": m.data_manutencao.isoformat() if m.data_manutencao else None,
        "programada_tipo": m.tipo_programado,
        "oleo_tipo": m.oleo_tipo,
        "filtro_ar_trocado": m.filtro_ar_trocado,
        "filtro_oleo_trocado": m.filtro_oleo_trocado,
        "filtro_cabine_trocado": m.filtro_cabine_trocado,
        "filtro_combustivel_trocado": m.filtro_combustivel_trocado,
        "periodicidade_km": m.periodicidade_km,
        "local_compra": m.local_compra,
    }
