import json
import os
import threading
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from urllib.parse import urlsplit

from flask import current_app
from flask_jwt_extended import get_jwt_identity
from pywebpush import WebPushException, webpush
from sqlalchemy import or_, select, update
from sqlalchemy.exc import SQLAlchemyError

from database import PushSubscription, Veiculo, db


_scheduler_lock = threading.Lock()
_scheduler_started = False
PUSH_HOSTS = {
    "fcm.googleapis.com",
    "updates.push.services.mozilla.com",
    "push.services.mozilla.com",
    "web.push.apple.com",
}


def _nome(veiculo):
    return f"{veiculo.modelo} {veiculo.ano_modelo}".strip()


def notificacoes_listar():
    usuario_id = int(get_jwt_identity())
    veiculos = db.session.execute(
        select(Veiculo).where(Veiculo.usuario_id == usuario_id)
    ).scalars().all()
    itens = []
    hoje = date.today()

    def add(veiculo, tipo, nivel, titulo):
        itens.append({
            "tipo": tipo,
            "nivel": nivel,
            "titulo": titulo,
            "veiculo_id": veiculo.id,
            "veiculo": _nome(veiculo),
        })

    for veiculo in veiculos:
        for tipo, rotulo in (("oleo", "óleo"), ("correia", "correia dentada"), ("pneus", "pneus")):
            registros = [m for m in veiculo.manutencoes if m.tipo_programado == tipo and m.periodicidade_km]
            if not registros or veiculo.km_atual is None:
                continue
            ultimo = max(registros, key=lambda m: (m.data_manutencao or date.min, m.id))
            proxima = ultimo.km_manutencao + ultimo.periodicidade_km
            faltam = proxima - veiculo.km_atual
            percentual = (veiculo.km_atual - ultimo.km_manutencao) / ultimo.periodicidade_km * 100
            if percentual >= 100:
                add(veiculo, tipo, "vermelho", f"Troca de {rotulo} vencida há {abs(int(faltam)):,} km".replace(",", "."))
            elif percentual >= 80:
                add(veiculo, tipo, "amarelo", f"Troca de {rotulo} se aproximando: faltam {int(faltam):,} km".replace(",", "."))

        if veiculo.alinhamento_geral and veiculo.alinhamento_geral.lower() != "alinhado":
            add(veiculo, "alinhamento", "amarelo", "Verificar alinhamento e balanceamento")

        for tipo, rotulo, status, vencimento in (
            ("ipva", "IPVA", veiculo.ipva_status, veiculo.ipva_vencimento),
            ("licenciamento", "Licenciamento", veiculo.licenciamento_status, veiculo.licenciamento_vencimento),
        ):
            pago = status and ("pago" in status.lower() or "em dia" in status.lower())
            if pago:
                continue
            if vencimento:
                dias = (vencimento - hoje).days
                if dias < 0:
                    add(veiculo, tipo, "vermelho", f"{rotulo} vencido há {abs(dias)} dia(s)")
                elif dias <= 30:
                    add(veiculo, tipo, "amarelo", f"{rotulo} vence em {dias} dia(s)")
            elif status:
                nivel = "vermelho" if status.lower() == "pendente" else "amarelo"
                add(veiculo, tipo, nivel, f"{rotulo}: {status}")

    return {"notificacoes": itens}, 200


def push_chave_publica():
    chave = current_app.config.get("VAPID_PUBLIC_KEY")
    if not chave:
        return {"error": "Notificações push não estão configuradas no servidor"}, 503
    return {"public_key": chave}, 200


def push_inscrever(dados):
    if not isinstance(dados, dict):
        return {"error": "Dados da inscrição push inválidos"}, 400
    usuario_id = int(get_jwt_identity())
    endpoint = dados.get("endpoint")
    keys = dados.get("keys") or {}
    timezone_name = dados.get("timezone")
    try:
        parsed_endpoint = urlsplit(endpoint) if isinstance(endpoint, str) else None
        endpoint_port = parsed_endpoint.port if parsed_endpoint else None
    except ValueError:
        return {"error": "Endpoint push inválido"}, 400
    if (
        not parsed_endpoint
        or parsed_endpoint.scheme != "https"
        or parsed_endpoint.hostname not in PUSH_HOSTS
        or parsed_endpoint.username
        or parsed_endpoint.password
        or endpoint_port
    ):
        return {"error": "Endpoint push inválido"}, 400
    if (
        not isinstance(keys, dict)
        or not isinstance(keys.get("p256dh"), str)
        or not 1 <= len(keys["p256dh"]) <= 255
        or not isinstance(keys.get("auth"), str)
        or not 1 <= len(keys["auth"]) <= 255
    ):
        return {"error": "Chaves push inválidas"}, 400
    if not isinstance(timezone_name, str) or len(timezone_name) > 64:
        return {"error": "Fuso horário inválido"}, 400
    try:
        ZoneInfo(timezone_name)
    except (TypeError, ZoneInfoNotFoundError):
        return {"error": "Fuso horário inválido"}, 400

    subscription = db.session.execute(
        select(PushSubscription).where(PushSubscription.endpoint == endpoint)
    ).scalar_one_or_none()
    if subscription and subscription.usuario_id != usuario_id:
        return {"error": "A inscrição push já está vinculada a outra conta"}, 409
    if not subscription:
        subscription = PushSubscription(usuario_id=usuario_id, endpoint=endpoint)
    subscription.p256dh = keys["p256dh"]
    subscription.auth = keys["auth"]
    subscription.timezone = timezone_name
    db.session.add(subscription)
    db.session.commit()
    return {"msg": "Lembrete semanal ativado"}, 201


def push_cancelar(dados):
    if not isinstance(dados, dict):
        return {"error": "Dados da inscrição push inválidos"}, 400
    usuario_id = int(get_jwt_identity())
    endpoint = dados.get("endpoint")
    if not isinstance(endpoint, str):
        return {"error": "Endpoint push inválido"}, 400
    subscription = db.session.execute(
        select(PushSubscription).where(
            PushSubscription.endpoint == endpoint,
            PushSubscription.usuario_id == usuario_id,
        )
    ).scalar_one_or_none()
    if subscription:
        db.session.delete(subscription)
        db.session.commit()
    return {"msg": "Lembrete semanal desativado"}, 200


def iniciar_agendador_lembrete(app):
    global _scheduler_started
    if not app.config.get("LEMBRETE_KM_AGENDADOR_ATIVO", True):
        return
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return
    if not app.config.get("VAPID_PUBLIC_KEY") or not app.config.get("VAPID_PRIVATE_KEY"):
        app.logger.warning("Lembretes push desativados: configure VAPID_PUBLIC_KEY e VAPID_PRIVATE_KEY.")
        return
    with _scheduler_lock:
        if _scheduler_started:
            return
        _scheduler_started = True
        thread = threading.Thread(target=_loop_lembretes, args=(app,), name="lembretes-push", daemon=True)
        thread.start()


def _loop_lembretes(app):
    while True:
        with app.app_context():
            try:
                _enviar_lembretes_do_hodometro(app)
            except SQLAlchemyError:
                app.logger.exception("Falha ao consultar inscrições de lembrete push.")
                db.session.rollback()
            finally:
                db.session.remove()
        time.sleep(60)


def _enviar_lembretes_do_hodometro(app):
    try:
        hora, minuto = (int(parte) for parte in app.config.get("LEMBRETE_KM_HORA", "08:00").split(":"))
    except (TypeError, ValueError):
        app.logger.error("LEMBRETE_KM_HORA deve estar no formato HH:MM.")
        return
    if not 0 <= hora <= 23 or not 0 <= minuto <= 59:
        app.logger.error("LEMBRETE_KM_HORA deve estar entre 00:00 e 23:59.")
        return
    inscricoes = db.session.execute(select(PushSubscription)).scalars().all()
    for inscricao in inscricoes:
        try:
            agora_local = datetime.now(ZoneInfo(inscricao.timezone))
        except ZoneInfoNotFoundError:
            app.logger.error("Fuso horário inválido na inscrição push %s: %s", inscricao.id, inscricao.timezone)
            continue
        minutos_apos_hora = (agora_local.hour * 60 + agora_local.minute) - (hora * 60 + minuto)
        if agora_local.weekday() != 0 or not 0 <= minutos_apos_hora < 5:
            continue

        semana = agora_local.date()
        resultado = db.session.execute(
            update(PushSubscription)
            .where(
                PushSubscription.id == inscricao.id,
                or_(
                    PushSubscription.ultimo_lembrete_semana.is_(None),
                    PushSubscription.ultimo_lembrete_semana < semana,
                ),
            )
            .values(ultimo_lembrete_semana=semana)
        )
        db.session.commit()
        if resultado.rowcount != 1:
            continue

        payload = json.dumps({
            "title": "Atualize a quilometragem",
            "body": "Informe o hodômetro dos seus veículos para manter os alertas atualizados.",
            "url": "/html/abastecimentos.html?atualizar_km=1",
        })
        try:
            webpush(
                subscription_info={
                    "endpoint": inscricao.endpoint,
                    "keys": {"p256dh": inscricao.p256dh, "auth": inscricao.auth},
                },
                data=payload,
                vapid_private_key=app.config["VAPID_PRIVATE_KEY"],
                vapid_claims={"sub": app.config["VAPID_CLAIMS_EMAIL"]},
            )
        except WebPushException as erro:
            app.logger.error("Falha ao enviar lembrete push para inscrição %s: %s", inscricao.id, erro)
            if erro.response and erro.response.status_code in (404, 410):
                db.session.delete(inscricao)
            else:
                db.session.execute(
                    update(PushSubscription)
                    .where(PushSubscription.id == inscricao.id, PushSubscription.ultimo_lembrete_semana == semana)
                    .values(ultimo_lembrete_semana=None)
                )
            db.session.commit()
