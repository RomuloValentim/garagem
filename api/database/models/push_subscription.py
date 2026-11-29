from datetime import datetime

from database.db import db


class PushSubscription(db.Model):
    __tablename__ = "push_subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    endpoint = db.Column(db.Text, nullable=False, unique=True)
    p256dh = db.Column(db.String(255), nullable=False)
    auth = db.Column(db.String(255), nullable=False)
    timezone = db.Column(db.String(64), nullable=False)
    ultimo_lembrete_semana = db.Column(db.Date, nullable=True)
    data_criado_em = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
