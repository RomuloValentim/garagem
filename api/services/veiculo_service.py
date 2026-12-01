# Regras de negócio dos veículos (cadastro, edição, impostos, comprovantes)
from datetime import date, datetime
from database import db, Veiculo, Usuario, Pneu, LeituraQuilometragem
from database.models.pneu import POSICOES_VALIDAS
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from flask_jwt_extended import get_jwt_identity
from services.plano_service import limite_de_veiculos
from services.acesso_service import bloquear_se_trial_expirado
from utils import salvar_arquivo


# cadastra um veículo novo, respeitando o teste grátis e o limite de veículos do plano
def veiculo_criar(dados):
    usuario_id = int(get_jwt_identity())

    usuario = db.session.get(Usuario, usuario_id)

    # se o teste grátis acabou, não deixa cadastrar (402)
    bloqueio = bloquear_se_trial_expirado(usuario)
    if bloqueio:
        return bloqueio

    # cada plano tem um limite de veículos (premium = sem limite)
    limite = limite_de_veiculos(usuario.plano)

    if limite is not None:
        total_atual = db.session.execute(
            select(Veiculo).where(Veiculo.usuario_id == usuario_id)
        ).scalars().all()

        if len(total_atual) >= limite:
            return {
                "error": f"Limite de veículos do plano '{usuario.plano}' atingido ({limite}). Faça upgrade de plano para adicionar mais."
            }, 403

    km_compra = dados.get("km_compra")
    km_atual = dados.get("km_atual", km_compra)

    veiculo = Veiculo(
        usuario_id=usuario_id,
        placa=str(dados["placa"]).upper().replace("-", "").strip(),
        renavam=str(dados["renavam"]),
        chassi=str(dados["chassi"]).strip().upper() if dados.get("chassi") else None,
        marca=dados["marca"],
        modelo=dados["modelo"],
        marca_modelo=f"{dados['marca']} {dados['modelo']}",
        ano_modelo=int(dados["ano_modelo"]),
        cor=dados["cor"],
        km_compra=float(km_compra) if km_compra not in (None, "") else None,
        km_atual=float(km_atual) if km_atual not in (None, "") else None,
    )

    try:
        db.session.add(veiculo)
        # flush manda pro banco sem finalizar, só pra já ter o id do veículo
        db.session.flush()  # já gera o veiculo.id sem precisar commitar ainda

        # todo veículo novo já nasce com os 5 registros de pneu (vazios)
        # todo veículo novo já nasce com os 5 pneus (vazios), pra tela de manutenção ter o que mostrar
        for posicao in POSICOES_VALIDAS:
            db.session.add(Pneu(veiculo_id=veiculo.id, posicao=posicao))

        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "Já existe um veículo cadastrado com essa placa ou RENAVAM"}, 409

    return {"msg": "Veículo cadastrado!", "veiculo": _veiculo_para_json(veiculo)}, 201


# lista só os veículos do usuário logado
def veiculos_listar():
    usuario_id = int(get_jwt_identity())

    veiculos = db.session.execute(select(Veiculo).where(Veiculo.usuario_id == usuario_id)).scalars().all()

    return {"veiculos": [_veiculo_para_json(v) for v in veiculos]}, 200


# busca um veículo pelo id, desde que seja do usuário
def veiculo_encontrar(veiculo_id):
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    return {"veiculo": _veiculo_para_json(veiculo)}, 200


# edita o veículo; só os campos da lista abaixo podem mudar
def veiculo_atualizar_dados(veiculo_id, dados):
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    # lista branca de campos editáveis (o RENAVAM fica de fora de propósito)
    campos_permitidos = [
        "marca", "modelo", "ano_modelo", "cor", "km_atual", "chassi",
    ]
    km_anterior = veiculo.km_atual
    for campo in campos_permitidos:
        if campo in dados:
            if campo == "km_atual" and veiculo.km_atual is not None and float(dados[campo]) < veiculo.km_atual:
                db.session.rollback()
                return {"error": "A quilometragem atual não pode ser reduzida"}, 400
            valor = dados[campo].strip().upper() if campo == "chassi" and dados[campo] else dados[campo]
            setattr(veiculo, campo, valor)

    if "km_atual" in dados and veiculo.km_atual is not None and veiculo.km_atual != km_anterior:
        db.session.add(LeituraQuilometragem(
            veiculo_id=veiculo.id,
            km=veiculo.km_atual,
            data_leitura=date.today(),
            origem="atualizacao",
        ))

    if "marca" in dados or "modelo" in dados:
        veiculo.marca_modelo = f"{veiculo.marca} {veiculo.modelo}"

    # a placa pode mudar (ex.: placa antiga -> Mercosul); guardamos sempre sem hífen e em maiúsculas
    if "placa" in dados:
        veiculo.placa = str(dados["placa"]).upper().replace("-", "").strip()

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "Já existe um veículo cadastrado com essa placa"}, 409

    return {"msg": "Veículo atualizado!", "veiculo": _veiculo_para_json(veiculo)}, 200


# atualiza status e valor do IPVA e do licenciamento
def veiculo_atualizar_impostos(veiculo_id, dados):
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    campos_permitidos = [
        "ipva_status", "ipva_valor", "ipva_vencimento",
        "licenciamento_status", "licenciamento_valor", "licenciamento_vencimento",
    ]
    for campo in campos_permitidos:
        if campo in dados:
            valor = dados[campo]
            if campo.endswith("_vencimento"):
                valor = datetime.strptime(valor, "%Y-%m-%d").date() if valor else None
            elif valor == "":
                valor = None
            setattr(veiculo, campo, valor)

    db.session.commit()

    return {"msg": "Impostos atualizados!", "veiculo": _veiculo_para_json(veiculo)}, 200


# apaga o veículo e, junto, manutenções, pneus e sinistros (cascade do model)
def veiculo_deletar(veiculo_id):
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    db.session.delete(veiculo)
    db.session.commit()

    return {"msg": "Veículo removido!"}, 200


# função de apoio: pega o veículo só se pertencer ao usuário (usada em vários lugares)
def _buscar_veiculo(veiculo_id, usuario_id):
    return db.session.execute(
        select(Veiculo).where(Veiculo.id == veiculo_id, Veiculo.usuario_id == usuario_id)
    ).scalar_one_or_none()


def _programacao_info(veiculo, tipo):
    registros = [m for m in veiculo.manutencoes if m.tipo_programado == tipo]
    ultimo = max(registros, key=lambda m: (m.data_manutencao or datetime.min.date(), m.id)) if registros else None
    if not ultimo:
        return {
            "km_ultima_troca": None, "data_ultima_troca": None,
            "intervalo": None, "km_proxima_troca": None,
            "km_faltam": None, "percentual": None, "tipo": None,
            "oficina": None, "local_compra": None,
        }

    km_ultimo = ultimo.km_manutencao
    intervalo = ultimo.periodicidade_km
    km_proxima = km_ultimo + intervalo if intervalo else None
    km_faltam = km_proxima - veiculo.km_atual if km_proxima is not None and veiculo.km_atual is not None else None
    percentual = None
    if intervalo and veiculo.km_atual is not None:
        percentual = round(max(0, (veiculo.km_atual - km_ultimo) / intervalo * 100), 1)
    return {
        "km_ultima_troca": km_ultimo,
        "data_ultima_troca": ultimo.data_manutencao.isoformat() if ultimo.data_manutencao else None,
        "intervalo": intervalo,
        "km_proxima_troca": km_proxima,
        "km_faltam": km_faltam,
        "percentual": percentual,
        "tipo": ultimo.oleo_tipo,
        "oficina": ultimo.oficina,
        "local_compra": ultimo.local_compra,
    }


# monta o dicionário completo do veículo que vai pro front (e pro chatbot)
def _veiculo_para_json(veiculo):
    return {
        "id": veiculo.id,
        "placa": veiculo.placa,
        "renavam": veiculo.renavam,
        "chassi": veiculo.chassi,
        "marca": veiculo.marca,
        "modelo": veiculo.modelo,
        "marca_modelo": veiculo.marca_modelo,
        "ano_modelo": veiculo.ano_modelo,
        "cor": veiculo.cor,
        "km_compra": veiculo.km_compra,
        "km_atual": veiculo.km_atual,
        "oleo": _programacao_info(veiculo, "oleo"),
        "correia": _programacao_info(veiculo, "correia"),
        "pneus_programados": _programacao_info(veiculo, "pneus"),
        "alinhamento": {
            "status": veiculo.alinhamento_geral,
            "data": veiculo.alinhamento_data.isoformat() if veiculo.alinhamento_data else None,
        },
        "ipva": {
            "status": veiculo.ipva_status,
            "valor": float(veiculo.ipva_valor) if veiculo.ipva_valor is not None else None,
            "vencimento": veiculo.ipva_vencimento.isoformat() if veiculo.ipva_vencimento else None,
            "tem_comprovante": bool(veiculo.ipva_comprovante_path),
        },
        "licenciamento": {
            "status": veiculo.licenciamento_status,
            "valor": float(veiculo.licenciamento_valor) if veiculo.licenciamento_valor is not None else None,
            "vencimento": veiculo.licenciamento_vencimento.isoformat() if veiculo.licenciamento_vencimento else None,
            "tem_comprovante": bool(veiculo.licenciamento_comprovante_path),
        },
        "tem_crlv": bool(veiculo.crlv_arquivo_path),
        "data_cadastro": veiculo.data_cadastro.isoformat() if veiculo.data_cadastro else None,
    }


# guarda o CRLV enviado, sem tentar ler ou alterar os dados do veículo
def veiculo_upload_crlv(veiculo_id, arquivo):
    usuario_id = int(get_jwt_identity())
    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    try:
        caminho = salvar_arquivo(arquivo, subpasta=f"crlv/{veiculo_id}")
    except ValueError as e:
        return {"error": str(e)}, 400

    veiculo.crlv_arquivo_path = caminho
    db.session.commit()

    return {"msg": "CRLV enviado!", "veiculo": _veiculo_para_json(veiculo)}, 201


# guarda o comprovante do IPVA/licenciamento na pasta uploads e salva o caminho no banco
def veiculo_upload_comprovante(veiculo_id, tipo_imposto, arquivo):
    """tipo_imposto: 'ipva' ou 'licenciamento'"""
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    try:
        caminho = salvar_arquivo(arquivo, subpasta=f"comprovantes/{tipo_imposto}")
    except ValueError as e:
        return {"error": str(e)}, 400

    if tipo_imposto == "ipva":
        veiculo.ipva_comprovante_path = caminho
    else:
        veiculo.licenciamento_comprovante_path = caminho

    db.session.commit()

    return {"msg": "Comprovante enviado!", "veiculo": _veiculo_para_json(veiculo)}, 201


# devolve o caminho do comprovante pra rota enviar o arquivo (só se o veículo for do usuário)
def veiculo_comprovante_caminho(veiculo_id, tipo_imposto):
    """Devolve o caminho absoluto do arquivo, já validando que pertence ao usuário logado."""
    usuario_id = int(get_jwt_identity())

    veiculo = _buscar_veiculo(veiculo_id, usuario_id)
    if not veiculo:
        return None

    caminho = veiculo.ipva_comprovante_path if tipo_imposto == "ipva" else veiculo.licenciamento_comprovante_path
    return caminho
