from datetime import datetime

from database.db import db


class LeituraQuilometragem(db.Model):
    __tablename__ = "leituras_quilometragem"

    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.Integer, db.ForeignKey("veiculos.id"), nullable=False)
    km = db.Column(db.Float, nullable=False)
    data_leitura = db.Column(db.Date, nullable=False)
    origem = db.Column(db.String(20), nullable=False)
    data_criado_em = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
