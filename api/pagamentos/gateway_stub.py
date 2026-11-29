"""
STUB de pagamento: ponto único onde o gateway (Stripe, Mercado Pago, Pix...) vai entrar.
Hoje sempre aprova, sem cobrar nada. Contrato: devolve (sucesso: bool, mensagem: str).
"""


# sempre aprova. Quando o Asaas estiver ligado (ASAAS_API_KEY), essa função nem é usada
def processar_pagamento(usuario, plano_id):
    return True, "pagamento simulado, nenhuma cobrança foi feita"
