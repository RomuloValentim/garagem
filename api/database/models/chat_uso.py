from datetime import datetime
from database.db import db


class ChatUso(db.Model):
    """Cada linha é uma pergunta feita ao assistente. Só serve pras métricas do admin
    (não guardo o texto da conversa, de propósito, por privacidade)."""
    __tablename__ = "chat_uso"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow, index=True)
