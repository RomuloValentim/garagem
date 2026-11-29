from datetime import datetime

from database.db import db


TIPOS_COMBUSTIVEL_VALIDOS = ("alcool", "gasolina")


class Abastecimento(db.Model):
    __tablename__ = "abastecimentos"

    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.Integer, db.ForeignKey("veiculos.id"), nullable=False)
    data_abastecimento = db.Column(db.Date, nullable=False)
    quantidade_litros = db.Column(db.Numeric(9, 3), nullable=False)
    tipo_combustivel = db.Column(db.String(20), nullable=False)
    valor = db.Column(db.Numeric(10, 2), nullable=False)
    data_criado_em = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
