# extensões do Flask criadas aqui (sem ligar no app ainda) pra não dar import circular
from flask_mail import Mail

# o app.py faz mail.init_app(app) depois
mail = Mail()
