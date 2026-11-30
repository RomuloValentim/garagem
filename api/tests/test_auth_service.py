import unittest

from flask import Flask
from flask_jwt_extended import JWTManager
from sqlalchemy import select

from database import db, Usuario
from services.auth_service import autenticar_usuario, token_de_usuario_sem_email_confirmado
from utils import gerar_senha_hash


class LoginEmailVerificationTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="chave-de-teste-com-tamanho-seguro-para-jwt",
        )
        db.init_app(self.app)
        JWTManager(self.app)

        with self.app.app_context():
            db.create_all()
            senha_hash = gerar_senha_hash("senha-teste")
            db.session.add_all([
                Usuario(
                    nome="Não Verificado",
                    email="nao-verificado@example.com",
                    senha=senha_hash,
                    verificado=False,
                ),
                Usuario(
                    nome="Verificado",
                    email="verificado@example.com",
                    senha=senha_hash,
                    verificado=True,
                ),
            ])
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def test_unverified_account_cannot_log_in_or_receive_token(self):
        with self.app.app_context():
            resposta, status = autenticar_usuario("nao-verificado@example.com", "senha-teste")

        self.assertEqual(status, 403)
        self.assertEqual(resposta, {"error": "Confirme seu e-mail antes de entrar"})
        self.assertNotIn("token", resposta)

    def test_verified_account_can_still_log_in(self):
        with self.app.app_context():
            resposta, status = autenticar_usuario("verificado@example.com", "senha-teste")

        self.assertEqual(status, 200)
        self.assertIn("token", resposta)
        self.assertTrue(resposta["usuario"]["verificado"])

    def test_existing_token_for_unverified_user_is_blocked(self):
        with self.app.app_context():
            usuario = db.session.execute(
                select(Usuario).where(Usuario.email == "nao-verificado@example.com")
            ).scalar_one()
            bloqueado = token_de_usuario_sem_email_confirmado({"sub": str(usuario.id)})

        self.assertTrue(bloqueado)

    def test_existing_token_for_verified_user_is_not_blocked(self):
        with self.app.app_context():
            usuario = db.session.execute(
                select(Usuario).where(Usuario.email == "verificado@example.com")
            ).scalar_one()
            bloqueado = token_de_usuario_sem_email_confirmado({"sub": str(usuario.id)})

        self.assertFalse(bloqueado)


if __name__ == "__main__":
    unittest.main()
