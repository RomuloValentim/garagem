from sqlalchemy import inspect, text

from database.db import db


COLUNAS_ADITIVAS = {
    "veiculos": {
        "chassi": "VARCHAR(17)",
        "ipva_vencimento": "DATE",
        "licenciamento_vencimento": "DATE",
        "crlv_arquivo_path": "VARCHAR(255)",
    },
    "manutencoes": {
        "programada_tipo": "VARCHAR(20)",
        "oleo_tipo": "VARCHAR(50)",
        "filtro_ar_trocado": "BOOLEAN",
        "filtro_oleo_trocado": "BOOLEAN",
        "filtro_cabine_trocado": "BOOLEAN",
        "filtro_combustivel_trocado": "BOOLEAN",
        "periodicidade_km": "FLOAT",
        "local_compra": "VARCHAR(150)",
    },
}


def atualizar_esquema_existente():
    """Adiciona colunas novas sem recriar tabelas nem apagar dados existentes."""
    inspector = inspect(db.engine)
    tabelas = set(inspector.get_table_names())

    with db.engine.begin() as conexao:
        for tabela, colunas in COLUNAS_ADITIVAS.items():
            if tabela not in tabelas:
                continue
            existentes = {coluna["name"] for coluna in inspector.get_columns(tabela)}
            for nome, tipo_sql in colunas.items():
                if nome not in existentes:
                    conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo_sql}"))
                    existentes.add(nome)
