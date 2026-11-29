from pagamentos import processar_pagamento
from services import config_service, asaas_service
from services.acesso_service import dias_restantes_trial, trial_expirado

# quantos veículos cada plano permite (None = sem limite)
LIMITES_POR_PLANO = {
    "free": 1,
    "basico": 2,
    "plus": 5,
    "premium": None,
}

# o que aparece na tela de planos. O preço dos planos pagos NÃO fica aqui:
# ele vem das configurações (o admin ajusta na página de Admin).
PLANOS_INFO = [
    {
        "id": "free",
        "nome": "Grátis (30 dias)",
        "preco": "R$ 0,00",
        "limite_veiculos": 1,
        "recursos": ["1 veículo", "Alertas de óleo e correia", "Notificações por e-mail"],
    },
    {
        "id": "basico",
        "nome": "Básico",
        "limite_veiculos": 2,
        "recursos": ["Cadastro com OCR do CRLV", "Alertas de óleo e correia", "Histórico de manutenções"],
    },
    {
        "id": "plus",
        "nome": "Plus",
        "limite_veiculos": 5,
        "recursos": ["Tudo do Básico", "Relatórios exportáveis em PDF", "Lembretes por e-mail e WhatsApp"],
    },
    {
        "id": "premium",
        "nome": "Premium",
        "limite_veiculos": None,
        "recursos": ["Tudo do Plus", "Gestão de frota (vários motoristas)", "Suporte prioritário"],
    },
]


def limite_de_veiculos(plano):
    # se o plano for desconhecido, cai no limite do free
    return LIMITES_POR_PLANO.get(plano, LIMITES_POR_PLANO["free"])


def _formatar_preco(valor):
    # 19.9 -> "R$ 19,90/mês"; se o preço ainda não foi definido, mostra "A definir"
    if valor <= 0:
        return "A definir"
    return f"R$ {valor:.2f}".replace(".", ",") + "/mês"


def listar_planos():
    """Lista os planos com o preço atual. Também avisa o front se o pagamento online (Asaas) está ligado."""
    planos = []
    for plano in PLANOS_INFO:
        copia = dict(plano)  # copio pra não alterar a lista original
        if plano["id"] != "free":
            copia["preco"] = _formatar_preco(config_service.obter_numero(f"preco_{plano['id']}"))
        planos.append(copia)
    return {"planos": planos, "pagamento_online": asaas_service.configurado()}, 200


def status_plano(usuario):
    return {
        "plano": usuario.plano,
        "limite_veiculos": limite_de_veiculos(usuario.plano),
        "trial_expirado": trial_expirado(usuario),
        "dias_restantes_trial": dias_restantes_trial(usuario),
    }, 200


def fazer_upgrade(usuario, novo_plano, dados=None):
    """Troca de plano.
    - Com o Asaas configurado: cria a cobrança e devolve o link. O plano só muda quando o webhook
      avisar que o pagamento caiu (ver asaas_service.processar_webhook).
    - Sem o Asaas (desenvolvimento): usa o pagamento de mentira e muda o plano na hora."""
    if novo_plano not in LIMITES_POR_PLANO or novo_plano == "free":
        return {"error": "Plano inválido"}, 400

    if asaas_service.configurado():
        return asaas_service.criar_cobranca(usuario, novo_plano, (dados or {}).get("cpf_cnpj"))

    sucesso, mensagem = processar_pagamento(usuario, novo_plano)
    if not sucesso:
        return {"error": mensagem}, 402

    from database import db  # import aqui dentro pra evitar import circular
    usuario.plano = novo_plano
    db.session.commit()

    return {"msg": f"Plano alterado para {novo_plano}! ({mensagem})", "plano": novo_plano}, 200
