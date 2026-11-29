from database.db import db
from datetime import datetime


# Tabela "usuarios": cada linha é uma pessoa que tem conta no sistema.
class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(35), nullable=False)
    email = db.Column(db.String(50), unique=True, nullable=False)
    # nunca guardo a senha pura: aqui fica só o hash (ver utils/hash.py)
    senha = db.Column(db.String(256), nullable=False)

    # dados do perfil do motorista (todos opcionais)
    cpf = db.Column(db.String(14))
    cnh = db.Column(db.String(20), nullable=True)  # opcional: nem todo dono de veículo tem CNH
    telefone = db.Column(db.String(20))
    endereco = db.Column(db.String(200))
    # quando a pessoa aceitou os termos da LGPD
    lgpd_aceite_em = db.Column(db.DateTime, nullable=True)

    # plano atual: free, basico, plus ou premium. Quem é free tem 30 dias de teste
    plano = db.Column(db.String(20), default="free", nullable=False)

    # a data de criação também é usada pra calcular o fim do teste grátis
    data_criado = db.Column(db.DateTime, default=datetime.utcnow)
    data_ultima_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    ativo = db.Column(db.Boolean, default=True)
    # vira True quando a pessoa clica no link de confirmação do e-mail
    verificado = db.Column(db.Boolean, default=False)

    # um usuário tem vários veículos; apagar o usuário apaga os veículos dele (cascade)
    veiculos = db.relationship("Veiculo", backref="usuario", lazy=True, cascade="all, delete-orphan")
    push_subscriptions = db.relationship("PushSubscription", backref="usuario", lazy=True, cascade="all, delete-orphan")
