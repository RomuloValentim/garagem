from datetime import datetime, timedelta

from flask import current_app
from sqlalchemy import select, func

from database import db, Usuario, Veiculo, Manutencao, Sinistro, Pagamento, ChatUso, STATUS_PAGOS
from services import config_service
from services.acesso_service import trial_expirado


def eh_admin(usuario):
    """Admin = quem tem o e-mail listado em ADMIN_EMAILS no .env (não precisei mexer na tabela de usuários)."""
    return bool(usuario and usuario.email and usuario.email.lower() in current_app.config["ADMIN_EMAILS"])


def _contar(consulta):
    return db.session.execute(consulta).scalar() or 0


def _cadastros_por_dia(dias=14):
    """Quantos usuários se cadastraram em cada um dos últimos N dias (inclui dias com zero)."""
    hoje = datetime.utcnow().date()
    inicio = hoje - timedelta(days=dias - 1)
    linhas = db.session.execute(
        select(func.date(Usuario.data_criado), func.count())
        .where(Usuario.data_criado >= datetime.combine(inicio, datetime.min.time()))
        .group_by(func.date(Usuario.data_criado))
    ).all()
    por_dia = {str(dia): total for dia, total in linhas}
    resultado = []
    for i in range(dias):
        dia = inicio + timedelta(days=i)
        resultado.append({"dia": dia.strftime("%d/%m"), "total": por_dia.get(dia.isoformat(), 0)})
    return resultado


def metricas():
    agora = datetime.utcnow()
    sete_dias, trinta_dias = agora - timedelta(days=7), agora - timedelta(days=30)

    # usuários por plano (free, basico, plus, premium)
    por_plano = {p: n for p, n in db.session.execute(select(Usuario.plano, func.count()).group_by(Usuario.plano)).all()}

    # quem está no plano grátis: ainda no período de teste ou já com o teste vencido?
    gratis = db.session.execute(select(Usuario).where(Usuario.plano == "free")).scalars().all()
    trial_vencido = sum(1 for u in gratis if trial_expirado(u))

    # pagamentos
    pagos = Pagamento.status.in_(STATUS_PAGOS)
    receita = db.session.execute(select(func.sum(Pagamento.valor)).where(pagos)).scalar() or 0

    return {
        "usuarios": {
            "total": _contar(select(func.count(Usuario.id))),
            "novos_7d": _contar(select(func.count(Usuario.id)).where(Usuario.data_criado >= sete_dias)),
            "novos_30d": _contar(select(func.count(Usuario.id)).where(Usuario.data_criado >= trinta_dias)),
            "verificados": _contar(select(func.count(Usuario.id)).where(Usuario.verificado.is_(True))),
            "por_plano": por_plano,
            "trial_ativo": len(gratis) - trial_vencido,
            "trial_vencido": trial_vencido,
        },
        "veiculos": _contar(select(func.count(Veiculo.id))),
        "manutencoes": _contar(select(func.count(Manutencao.id))),
        "sinistros": _contar(select(func.count(Sinistro.id))),
        "pagamentos": {
            "pendentes": _contar(select(func.count(Pagamento.id)).where(Pagamento.status == "PENDING")),
            "pagos": _contar(select(func.count(Pagamento.id)).where(pagos)),
            "receita": float(receita),
        },
        "chat": {
            "hoje": _contar(select(func.count(ChatUso.id)).where(ChatUso.criado_em >= datetime.combine(agora.date(), datetime.min.time()))),
            "7d": _contar(select(func.count(ChatUso.id)).where(ChatUso.criado_em >= sete_dias)),
            "total": _contar(select(func.count(ChatUso.id))),
            "usuarios_7d": _contar(select(func.count(func.distinct(ChatUso.usuario_id))).where(ChatUso.criado_em >= sete_dias)),
        },
        "cadastros_por_dia": _cadastros_por_dia(),
    }


def usuarios_recentes(limite=15):
    linhas = db.session.execute(select(Usuario).order_by(Usuario.id.desc()).limit(limite)).scalars().all()
    return [{
        "nome": u.nome, "email": u.email, "plano": u.plano,
        "verificado": bool(u.verificado), "ativo": bool(u.ativo),
        "criado_em": u.data_criado.isoformat() if u.data_criado else None,
        "veiculos": _contar(select(func.count(Veiculo.id)).where(Veiculo.usuario_id == u.id)),
    } for u in linhas]


def pagamentos_recentes(limite=10):
    linhas = db.session.execute(
        select(Pagamento, Usuario.nome).join(Usuario, Usuario.id == Pagamento.usuario_id)
        .order_by(Pagamento.id.desc()).limit(limite)
    ).all()
    return [{
        "usuario": nome, "plano": p.plano, "valor": float(p.valor), "status": p.status,
        "criado_em": p.criado_em.isoformat() if p.criado_em else None,
    } for p, nome in linhas]


def integracoes():
    """Mostra só SE cada serviço está configurado. Nunca devolve chave, senha ou token."""
    cfg = current_app.config
    uri = str(cfg.get("SQLALCHEMY_DATABASE_URI") or "")
    if cfg["ENV"] == "production":
        email = (
            "Gmail API"
            if cfg.get("GMAIL_CLIENT_ID")
            and cfg.get("GMAIL_CLIENT_SECRET")
            and cfg.get("GMAIL_REFRESH_TOKEN")
            and cfg.get("GMAIL_SENDER")
            else None
        )
    else:
        email = "SMTP" if cfg.get("MAIL_USERNAME") and cfg.get("MAIL_PASSWORD") else "Log no console"
    return {
        "ambiente": cfg["ENV"],
        "banco": "SQLite (arquivo local)" if uri.startswith("sqlite") else "PostgreSQL" if uri.startswith("postgres") else "Outro",
        "gemini": bool(cfg.get("GEMINI_API_KEY")),
        "asaas": bool(cfg.get("ASAAS_API_KEY")),
        "asaas_ambiente": cfg.get("ASAAS_AMBIENTE"),
        "asaas_webhook": bool(cfg.get("ASAAS_WEBHOOK_TOKEN")),
        "email": email,
    }


def painel():
    """Tudo que a página de admin precisa, numa resposta só (menos viagens pro servidor)."""
    return {
        "metricas": metricas(),
        "usuarios": usuarios_recentes(),
        "pagamentos": pagamentos_recentes(),
        "integracoes": integracoes(),
        "configuracoes": config_service.todas(),
    }, 200
