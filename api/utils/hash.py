from werkzeug.security import generate_password_hash, check_password_hash


# transforma a senha em hash antes de salvar no banco (o werkzeug cuida do salt e do algoritmo)
def gerar_senha_hash(senha):
    return generate_password_hash(senha)


# compara a senha digitada no login com o hash salvo
def verificar_senha_hash(senha_registrada, senha_digitada):
    return check_password_hash(senha_registrada, senha_digitada)
