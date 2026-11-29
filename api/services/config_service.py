import re
from flask import current_app
from database import db, Configuracao

# Todas as configurações que o admin pode editar.
# formato:  chave -> (nome do atributo no config.py que serve de valor padrão, valor padrão final)
CHAVES = {
    "preco_basico":    ("PRECO_BASICO", "0"),
    "preco_plus":      ("PRECO_PLUS", "0"),
    "preco_premium":   ("PRECO_PREMIUM", "0"),
    "chat_limite_min": ("CHAT_LIMITE_MIN", "10"),
    "chat_limite_dia": ("CHAT_LIMITE_DIA", "100"),
    "chat_ativo":      ("CHAT_ATIVO", "1"),
    "gemini_model":    ("GEMINI_MODEL", "gemini-4-hydrogen"),
}


def obter(chave):
    """Devolve o valor (texto) de uma configuração.
    Primeiro olho no banco (o que o admin salvou); se não tiver nada, uso o padrão do config.py/.env."""
    atributo, padrao = CHAVES[chave]
    linha = db.session.get(Configuracao, chave)
    if linha is not None:
        return linha.valor
    return str(current_app.config.get(atributo, padrao))


def obter_numero(chave):
    # converte pra número; se o valor estiver estragado, devolve 0 em vez de quebrar a aplicação
    try:
        return float(str(obter(chave)).replace(",", "."))
    except ValueError:
        return 0.0


def obter_inteiro(chave):
    return int(obter_numero(chave))


def todas():
    """Dicionário com o valor atual de todas as configurações (usado na tela de admin)."""
    return {chave: obter(chave) for chave in CHAVES}


def _validar(chave, valor):
    """Confere se o valor faz sentido pra aquela chave. Devolve (valor_limpo, mensagem_de_erro)."""
    valor = str(valor).strip().replace(",", ".") if chave.startswith("preco") else str(valor).strip()
    try:
        if chave.startswith("preco_"):
            numero = float(valor)
            if not 0 <= numero <= 10000:
                return None, "O preço deve ficar entre 0 e 10.000."
            return f"{numero:.2f}", None
        if chave.startswith("chat_limite"):
            numero = int(valor)
            if not 1 <= numero <= 1000:
                return None, "O limite do chat deve ficar entre 1 e 1.000."
            return str(numero), None
    except ValueError:
        return None, "Digite um número válido."
    if chave == "chat_ativo":
        return (valor, None) if valor in ("0", "1") else (None, "Valor inválido para ativar/desativar o chat.")
    if chave == "gemini_model":
        return (valor, None) if re.fullmatch(r"[A-Za-z0-9._-]{3,60}", valor) else (None, "Nome de modelo inválido.")
    return None, "Campo desconhecido."


def salvar(dados):
    """Valida tudo antes de gravar. Se algum campo estiver errado, não grava nada."""
    limpos = {}
    for chave, valor in dados.items():
        if chave not in CHAVES:
            return {"error": f"Campo desconhecido: {chave}"}, 400
        limpo, erro = _validar(chave, valor)
        if erro:
            return {"error": f"{chave}: {erro}"}, 400
        limpos[chave] = limpo

    for chave, valor in limpos.items():
        linha = db.session.get(Configuracao, chave)
        if linha:
            linha.valor = valor
        else:
            db.session.add(Configuracao(chave=chave, valor=valor))
    db.session.commit()
    return {"msg": "Configurações salvas!", "configuracoes": todas()}, 200
