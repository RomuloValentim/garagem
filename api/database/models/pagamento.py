from datetime import datetime
from database.db import db

# Status que o Asaas usa quando o dinheiro realmente entrou.
# Eu guardo o status do jeito que o Asaas manda, pra não precisar traduzir nada.
STATUS_PAGOS = ("CONFIRMED", "RECEIVED", "RECEIVED_IN_CASH")


class Pagamento(db.Model):
    """Uma cobrança criada no Asaas para o usuário trocar de plano."""
    __tablename__ = "pagamentos"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)

    plano = db.Column(db.String(20), nullable=False)      # plano que o usuário vai ganhar quando pagar
    valor = db.Column(db.Numeric(10, 2), nullable=False)  # valor cobrado na hora (o preço pode mudar depois)

    # ids que o Asaas devolve. O asaas_payment_id é o que chega no webhook, por isso é único e tem índice.
    asaas_customer_id = db.Column(db.String(60))
    asaas_payment_id = db.Column(db.String(60), unique=True, index=True)
    invoice_url = db.Column(db.String(300))               # link da página de pagamento (Pix, boleto ou cartão)

    status = db.Column(db.String(30), default="PENDING")  # PENDING, RECEIVED, CONFIRMED, OVERDUE, REFUNDED...
    ultimo_evento = db.Column(db.String(60))              # último evento do webhook que a gente processou

    criado_em = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    pago_em = db.Column(db.DateTime, nullable=True)
