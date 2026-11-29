from database.db import db

# as 5 posições possíveis; os validators usam essa lista pra recusar valores errados
POSICOES_VALIDAS = [
    "Dianteiro esquerdo",
    "Dianteiro direito",
    "Traseiro esquerdo",
    "Traseiro direito",
    "Estepe",
]


# Tabela "pneus": cada veículo tem um registro por posição (4 rodas + estepe)
class Pneu(db.Model):
    __tablename__ = "pneus"

    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.Integer, db.ForeignKey("veiculos.id"), nullable=False)
    posicao = db.Column(db.String(30), nullable=False)  # uma das POSICOES_VALIDAS
    marca = db.Column(db.String(50))
    data_troca = db.Column(db.Date, nullable=True)
