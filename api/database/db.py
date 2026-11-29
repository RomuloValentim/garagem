# Banco de dados: aqui só crio o objeto "db" do SQLAlchemy.
# Todos os models e services importam esse mesmo objeto (nunca criar outro).
from flask_sqlalchemy import SQLAlchemy

# o app.py liga esse objeto no Flask com db.init_app(app)
db = SQLAlchemy()
