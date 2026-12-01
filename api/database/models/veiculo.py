from database.db import db
from datetime import datetime


# Tabela "veiculos": o carro do usuário, com os dados de manutenção e impostos dele.
class Veiculo(db.Model):
    __tablename__ = "veiculos"

    id = db.Column(db.Integer, primary_key=True)
    # dono do veículo (chave estrangeira pra tabela de usuários)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)

    # placa e renavam são únicos: não dá pra cadastrar o mesmo carro duas vezes
    placa = db.Column(db.String(10), unique=True, nullable=False)
    renavam = db.Column(db.String(20), unique=True, nullable=False)
    chassi = db.Column(db.String(17), nullable=True)
    marca = db.Column(db.String(50), nullable=False)
    modelo = db.Column(db.String(50), nullable=False)
    # texto junto, tipo "Chevrolet Onix", pra facilitar exibir na tela
    marca_modelo = db.Column(db.String(100), nullable=False)
    ano_modelo = db.Column(db.Integer, nullable=False)
    cor = db.Column(db.String(30), nullable=False)

    # km_compra = quando comprou; km_atual = quanto o carro tem hoje
    km_compra = db.Column(db.Float, nullable=True)
    km_atual = db.Column(db.Float, nullable=True)
    km_ha_6_meses = db.Column(db.Float, nullable=True)  # legado; os relatórios usam leituras reais

    # --- Óleo: guardo o km da última troca e de quanto em quanto km trocar ---
    # Óleo
    oleo_km_ultima_troca = db.Column(db.Float, nullable=True)
    oleo_intervalo = db.Column(db.Float, nullable=True)
    oleo_tipo = db.Column(db.String(50), nullable=True)

    # --- Correia dentada: mesma ideia do óleo, só que o intervalo é bem maior ---
    # Correia dentada
    correia_km_ultima_troca = db.Column(db.Float, nullable=True)
    correia_intervalo = db.Column(db.Float, nullable=True)

    # --- Alinhamento: é do carro inteiro e não de cada pneu ---
    # Alinhamento é do carro inteiro, não por pneu
    alinhamento_geral = db.Column(db.String(20), nullable=True)
    alinhamento_data = db.Column(db.Date, nullable=True)

    # --- Impostos: status (Pago/Pendente), valor e o caminho do comprovante enviado ---
    # Impostos
    ipva_status = db.Column(db.String(30), nullable=True)
    ipva_valor = db.Column(db.Numeric(10, 2), nullable=True)
    ipva_vencimento = db.Column(db.Date, nullable=True)
    ipva_comprovante_path = db.Column(db.String(255), nullable=True)

    licenciamento_status = db.Column(db.String(30), nullable=True)
    licenciamento_valor = db.Column(db.Numeric(10, 2), nullable=True)
    licenciamento_vencimento = db.Column(db.Date, nullable=True)
    licenciamento_comprovante_path = db.Column(db.String(255), nullable=True)
    crlv_arquivo_path = db.Column(db.String(255), nullable=True)

    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    data_ultima_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relacionamentos: se apagar o veículo, apaga junto manutenções, pneus e sinistros
    manutencoes = db.relationship("Manutencao", backref="veiculo", lazy=True, cascade="all, delete-orphan")
    pneus = db.relationship("Pneu", backref="veiculo", lazy=True, cascade="all, delete-orphan")
    sinistros = db.relationship("Sinistro", backref="veiculo", lazy=True, cascade="all, delete-orphan")
    abastecimentos = db.relationship("Abastecimento", backref="veiculo", lazy=True, cascade="all, delete-orphan")
    leituras_km = db.relationship("LeituraQuilometragem", backref="veiculo", lazy=True, cascade="all, delete-orphan")
