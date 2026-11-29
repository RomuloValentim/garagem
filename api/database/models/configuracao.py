from datetime import datetime
from database.db import db


class Configuracao(db.Model):
    """Configurações que o admin pode mudar pela tela, sem mexer no .env.
    É uma tabelinha de chave/valor: tudo vira texto e quem lê converte pro tipo certo."""
    __tablename__ = "configuracoes"

    chave = db.Column(db.String(60), primary_key=True)
    valor = db.Column(db.Text, nullable=False)
    atualizado_em = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
