from database.db import db
from datetime import datetime
import unicodedata


TIPOS_PROGRAMADOS = {
    "oleo": "Troca de óleo",
    "correia": "Troca de correia dentada",
    "pneus": "Troca de pneus",
}


def classificar_manutencao(tipo):
    """Classifica registros antigos pelo nome sem depender de novos campos."""
    texto = "".join(
        caractere for caractere in unicodedata.normalize("NFD", tipo or "")
        if unicodedata.category(caractere) != "Mn"
    ).lower()
    if "troca de oleo" in texto:
        return "oleo"
    if "correia" in texto and "troca" in texto:
        return "correia"
    if "pneu" in texto and "troca" in texto:
        return "pneus"
    return None


class Manutencao(db.Model):
    __tablename__ = "manutencoes"

    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.Integer, db.ForeignKey("veiculos.id"), nullable=False)

    tipo_manutencao = db.Column(db.String(100), nullable=False)
    oficina = db.Column(db.String(100))  # texto livre, digitado na hora — não é uma entidade própria
    valor = db.Column(db.Numeric(10, 2), default=0)
    km_manutencao = db.Column(db.Float, nullable=False)
    garantia_dias = db.Column(db.Integer, nullable=True)  # None/0 = sem garantia

    data_manutencao = db.Column(db.Date, default=datetime.utcnow)
    data_criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    data_ultima_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    programada_tipo = db.Column(db.String(20), nullable=True)
    oleo_tipo = db.Column(db.String(50), nullable=True)
    filtro_ar_trocado = db.Column(db.Boolean, nullable=True)
    filtro_oleo_trocado = db.Column(db.Boolean, nullable=True)
    filtro_cabine_trocado = db.Column(db.Boolean, nullable=True)
    filtro_combustivel_trocado = db.Column(db.Boolean, nullable=True)
    periodicidade_km = db.Column(db.Float, nullable=True)
    local_compra = db.Column(db.String(150), nullable=True)

    @property
    def tipo_programado(self):
        return self.programada_tipo or classificar_manutencao(self.tipo_manutencao)
