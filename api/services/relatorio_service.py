# Relatório de gastos com manutenção do veículo
from datetime import date, datetime
from collections import defaultdict
from database import db, Manutencao, Veiculo, Abastecimento, LeituraQuilometragem
from sqlalchemy import select
from flask_jwt_extended import get_jwt_identity


# soma os gastos do período, agrupa por mês (pro gráfico) e calcula o custo por km
def relatorio_gerar(veiculo_id, data_de=None, data_ate=None):
    usuario_id = int(get_jwt_identity())

    veiculo = db.session.execute(
        select(Veiculo).where(Veiculo.id == veiculo_id, Veiculo.usuario_id == usuario_id)
    ).scalar_one_or_none()

    if not veiculo:
        return {"error": "Veículo não encontrado"}, 404

    hoje = date.today()
    # se o front não mandar datas, uso do dia 1 do mês até hoje
    de = datetime.strptime(data_de, "%Y-%m-%d").date() if data_de else hoje.replace(day=1)
    ate = datetime.strptime(data_ate, "%Y-%m-%d").date() if data_ate else hoje

    manutencoes = db.session.execute(
        select(Manutencao).where(
            Manutencao.veiculo_id == veiculo_id,
            Manutencao.data_manutencao >= de,
            Manutencao.data_manutencao <= ate,
        )
    ).scalars().all()
    abastecimentos = db.session.execute(
        select(Abastecimento).where(
            Abastecimento.veiculo_id == veiculo_id,
            Abastecimento.data_abastecimento >= de,
            Abastecimento.data_abastecimento <= ate,
        )
    ).scalars().all()

    total_periodo = sum(float(m.valor or 0) for m in manutencoes)
    total_periodo += sum(float(item.valor or 0) for item in abastecimentos)

    por_mes = defaultdict(float)
    for m in manutencoes:
        chave = m.data_manutencao.strftime("%Y-%m")
        por_mes[chave] += float(m.valor or 0)
    for item in abastecimentos:
        chave = item.data_abastecimento.strftime("%Y-%m")
        por_mes[chave] += float(item.valor or 0)

    grafico = [
        {"mes": datetime.strptime(chave, "%Y-%m").strftime("%b/%y"), "valor": round(valor, 2)}
        for chave, valor in sorted(por_mes.items())
    ]

    leituras = db.session.execute(
        select(LeituraQuilometragem).where(
            LeituraQuilometragem.veiculo_id == veiculo_id,
            LeituraQuilometragem.data_leitura <= ate,
        )
    ).scalars().all()
    observacoes = [(item.data_leitura, item.km) for item in leituras]
    observacoes.extend(
        (m.data_manutencao, m.km_manutencao)
        for m in veiculo.manutencoes
        if m.data_manutencao and m.data_manutencao <= ate
    )
    if veiculo.km_atual is not None and ate >= hoje:
        observacoes.append((hoje, veiculo.km_atual))
    inicio = max(
        ((index, item) for index, item in enumerate(observacoes) if item[0] <= de),
        default=None,
        key=lambda x: (x[1][0], x[0]),
    )
    fim = max(
        ((index, item) for index, item in enumerate(observacoes) if item[0] <= ate),
        default=None,
        key=lambda x: (x[1][0], x[0]),
    )
    inicio = inicio[1] if inicio else None
    fim = fim[1] if fim else None
    km_rodado = fim[1] - inicio[1] if inicio and fim and fim[0] > inicio[0] and fim[1] > inicio[1] else None
    custo_por_km = round(total_periodo / km_rodado, 2) if km_rodado else None

    return {
        "periodo": {"de": de.isoformat(), "ate": ate.isoformat()},
        "total_periodo": round(total_periodo, 2),
        "quantidade_manutencoes": len(manutencoes),
        "quantidade_abastecimentos": len(abastecimentos),
        "custo_por_km": custo_por_km,
        "grafico_por_mes": grafico,
    }, 200
