"""
Integração com o Asaas (pagamentos).

Fluxo que eu montei:
  1. O usuário escolhe um plano  ->  POST /pagamentos/asaas/cobranca
     (a gente cria o cliente e a cobrança no Asaas e devolve o link de pagamento)
  2. O usuário paga no link do Asaas (Pix, boleto ou cartão)
  3. O Asaas avisa a gente  ->  POST /pagamentos/asaas/webhook
     (aqui a gente confirma o token, marca o pagamento como pago e muda o plano do usuário)

Documentação: https://docs.asaas.com
"""
import hmac
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta

from flask import current_app
from sqlalchemy import select

from database import db, Usuario, Pagamento, STATUS_PAGOS
from services import config_service

PLANOS_PAGOS = ("basico", "plus", "premium")


class AsaasErro(Exception):
    """Erro ao conversar com o Asaas. Guarda também o status HTTP que a gente vai devolver pro front."""

    def __init__(self, mensagem, status=502):
        super().__init__(mensagem)
        self.status = status


def configurado():
    # o pagamento online só liga se a chave de API estiver preenchida no .env
    return bool(current_app.config.get("ASAAS_API_KEY"))


def _base_url():
    # o Asaas tem dois endereços: sandbox (testes, dinheiro de mentira) e produção
    if current_app.config.get("ASAAS_AMBIENTE") == "producao":
        return "https://api.asaas.com/v3"
    return "https://api-sandbox.asaas.com/v3"


def _chamar(metodo, caminho, corpo=None):
    """Faz uma requisição na API do Asaas e devolve o JSON da resposta."""
    req = urllib.request.Request(
        _base_url() + caminho,
        data=json.dumps(corpo).encode("utf-8") if corpo is not None else None,
        method=metodo,
        headers={
            "Content-Type": "application/json",
            "access_token": current_app.config["ASAAS_API_KEY"],  # a chave vai nesse header
            "User-Agent": "garagem-app",  # o Asaas exige um User-Agent com o nome da aplicação
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resposta:
            return json.loads(resposta.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "ignore")
        current_app.logger.error("Asaas HTTP %s em %s: %s", e.code, caminho, detalhe[:500])
        try:
            # o Asaas devolve {"errors":[{"description":"..."}]}; mostro a primeira mensagem pro usuário
            mensagem = json.loads(detalhe)["errors"][0]["description"]
        except Exception:
            mensagem = "O Asaas recusou a solicitação."
        raise AsaasErro(mensagem, 502 if e.code >= 500 else 400)
    except Exception:
        current_app.logger.exception("Falha ao chamar o Asaas")
        raise AsaasErro("Não foi possível falar com o Asaas agora. Tente de novo em instantes.", 504)


def _so_digitos(texto):
    return "".join(c for c in str(texto or "") if c.isdigit())


def _cliente_asaas(usuario, cpf_cnpj):
    """Devolve o id do cliente no Asaas. Se o usuário já pagou/gerou cobrança antes, reaproveito o mesmo cliente."""
    anterior = db.session.execute(
        select(Pagamento.asaas_customer_id)
        .where(Pagamento.usuario_id == usuario.id, Pagamento.asaas_customer_id.is_not(None))
        .order_by(Pagamento.id.desc()).limit(1)
    ).scalar_one_or_none()
    if anterior:
        return anterior

    cliente = _chamar("POST", "/customers", {
        "name": usuario.nome,
        "email": usuario.email,
        "cpfCnpj": cpf_cnpj,
        "externalReference": str(usuario.id),  # guarda o nosso id pra facilitar achar depois
    })
    return cliente["id"]


def criar_cobranca(usuario, plano_id, cpf_cnpj=None):
    """Cria a cobrança do plano e devolve o link de pagamento. Retorna (dict, status_http)."""
    if not configurado():
        return {"error": "O pagamento online ainda não foi configurado (falta ASAAS_API_KEY)."}, 503
    if plano_id not in PLANOS_PAGOS:
        return {"error": "Plano inválido"}, 400

    valor = config_service.obter_numero(f"preco_{plano_id}")
    if valor <= 0:
        return {"error": "O preço deste plano ainda não foi definido."}, 400

    # o Asaas só gera cobrança se o cliente tiver CPF ou CNPJ
    documento = _so_digitos(cpf_cnpj or usuario.cpf)
    if len(documento) not in (11, 14):
        return {"error": "Informe um CPF ou CNPJ válido para gerar a cobrança.", "precisa_cpf_cnpj": True}, 400

    # se o usuário clicar duas vezes, não crio outra cobrança: devolvo a que já está aberta
    recente = db.session.execute(
        select(Pagamento).where(
            Pagamento.usuario_id == usuario.id, Pagamento.plano == plano_id,
            Pagamento.status == "PENDING", Pagamento.invoice_url.is_not(None),
            Pagamento.criado_em >= datetime.utcnow() - timedelta(days=2),
        ).order_by(Pagamento.id.desc()).limit(1)
    ).scalar_one_or_none()
    if recente:
        return {"msg": "Você já tem uma cobrança em aberto para este plano.",
                "pagamento_url": recente.invoice_url, "pagamento_id": recente.id}, 200

    try:
        cliente_id = _cliente_asaas(usuario, documento)

        # salvo a cobrança no nosso banco ANTES de chamar o Asaas, pra ter o id local (flush gera o id)
        pagamento = Pagamento(usuario_id=usuario.id, plano=plano_id, valor=valor,
                              asaas_customer_id=cliente_id, status="CRIANDO")
        db.session.add(pagamento)
        db.session.flush()

        cobranca = _chamar("POST", "/payments", {
            "customer": cliente_id,
            "billingType": "UNDEFINED",  # UNDEFINED = o cliente escolhe Pix, boleto ou cartão na página do Asaas
            "value": valor,
            "dueDate": (date.today() + timedelta(days=3)).isoformat(),  # vence em 3 dias
            "description": f"garagem. - plano {plano_id}",
            "externalReference": f"pagamento-{pagamento.id}",
        })
        pagamento.asaas_payment_id = cobranca["id"]
        pagamento.status = cobranca.get("status", "PENDING")
        pagamento.invoice_url = cobranca.get("invoiceUrl")
        db.session.commit()
    except AsaasErro as e:
        db.session.rollback()  # desfaz o registro local se o Asaas falhou
        return {"error": str(e)}, e.status

    return {"msg": "Cobrança criada! Finalize o pagamento no link.",
            "pagamento_url": pagamento.invoice_url, "pagamento_id": pagamento.id}, 201


def processar_webhook(token_recebido, corpo):
    """Recebe o aviso do Asaas. Importante: o Asaas reenvia o evento se a gente não responder 2xx
    (entrega "pelo menos uma vez"), então tudo aqui precisa ser idempotente: processar duas vezes
    o mesmo evento não pode dar problema."""
    esperado = current_app.config.get("ASAAS_WEBHOOK_TOKEN")
    if not esperado:
        # sem token configurado eu prefiro recusar tudo do que aceitar qualquer requisição na rua
        return {"error": "Webhook não configurado (falta ASAAS_WEBHOOK_TOKEN)."}, 503
    # compare_digest compara em tempo constante (evita descobrir o token por tentativa e erro)
    if not hmac.compare_digest(str(token_recebido or ""), esperado):
        return {"error": "Token inválido"}, 401

    evento = corpo.get("event")
    dados_pagamento = corpo.get("payment") or {}
    asaas_id = dados_pagamento.get("id")

    pagamento = None
    if asaas_id:
        pagamento = db.session.execute(
            select(Pagamento).where(Pagamento.asaas_payment_id == asaas_id)
        ).scalar_one_or_none()
    if not pagamento:
        # evento de uma cobrança que não é nossa. Respondo 200 mesmo assim, senão o Asaas fica reenviando
        current_app.logger.info("Webhook Asaas ignorado (%s, %s): pagamento desconhecido", evento, asaas_id)
        return {"received": True}, 200

    pagamento.ultimo_evento = evento
    usuario = db.session.get(Usuario, pagamento.usuario_id)

    if evento in ("PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"):
        if pagamento.status not in STATUS_PAGOS:  # só faz na primeira vez (idempotência)
            pagamento.status = "RECEIVED" if evento == "PAYMENT_RECEIVED" else "CONFIRMED"
            pagamento.pago_em = datetime.utcnow()
        usuario.plano = pagamento.plano  # libera o plano que o usuário comprou
    elif evento == "PAYMENT_OVERDUE":
        if pagamento.status not in STATUS_PAGOS:
            pagamento.status = "OVERDUE"
    elif evento in ("PAYMENT_REFUNDED", "PAYMENT_CHARGEBACK_REQUESTED"):
        pagamento.status = "REFUNDED" if evento == "PAYMENT_REFUNDED" else "CHARGEBACK"
        if usuario.plano == pagamento.plano:
            usuario.plano = "free"  # devolveu o dinheiro, então tira o plano
    elif evento == "PAYMENT_DELETED":
        if pagamento.status not in STATUS_PAGOS:
            pagamento.status = "DELETED"
    # os outros eventos (criado, atualizado, boleto visualizado...) só ficam registrados em ultimo_evento

    db.session.commit()
    return {"received": True}, 200


def pagamentos_do_usuario(usuario):
    """Lista os pagamentos do usuário (mais novos primeiro) pra tela de planos."""
    linhas = db.session.execute(
        select(Pagamento).where(Pagamento.usuario_id == usuario.id).order_by(Pagamento.id.desc()).limit(20)
    ).scalars().all()
    return {"pagamentos": [{
        "id": p.id, "plano": p.plano, "valor": float(p.valor), "status": p.status,
        "pagamento_url": p.invoice_url if p.status == "PENDING" else None,
        "criado_em": p.criado_em.isoformat() if p.criado_em else None,
        "pago_em": p.pago_em.isoformat() if p.pago_em else None,
    } for p in linhas]}, 200
