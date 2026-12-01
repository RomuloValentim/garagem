import os
import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from werkzeug.datastructures import FileStorage

from database import db
from database.models.usuario import Usuario
from database.models.veiculo import Veiculo
from routes import veiculo_bp
from services.veiculo_service import veiculo_upload_crlv


class CrlvUploadTests(unittest.TestCase):
    def setUp(self):
        self.uploads = TemporaryDirectory()
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            SECRET_KEY="test",
            JWT_SECRET_KEY="crlv-upload-tests-secret-key-32-chars",
            UPLOAD_FOLDER=self.uploads.name,
        )
        db.init_app(self.app)
        JWTManager(self.app)
        self.app.register_blueprint(veiculo_bp)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            dono = Usuario(nome="Dono", email="dono@example.com", senha="hash")
            outro_usuario = Usuario(nome="Outro", email="outro@example.com", senha="hash")
            db.session.add_all([dono, outro_usuario])
            db.session.flush()
            veiculo = Veiculo(
                usuario_id=dono.id,
                placa="ABC1D23",
                renavam="12345678901",
                marca="Fiat",
                modelo="Mobi",
                marca_modelo="Fiat Mobi",
                ano_modelo=2017,
                cor="Vermelho",
            )
            db.session.add(veiculo)
            db.session.commit()
            self.usuario_id = dono.id
            self.outro_usuario_id = outro_usuario.id
            self.veiculo_id = veiculo.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.uploads.cleanup()

    @staticmethod
    def arquivo(nome="documento.pdf"):
        return FileStorage(
            stream=BytesIO(b"%PDF-1.7\narquivo de teste"),
            filename=nome,
            content_type="application/pdf",
        )

    def test_upload_saves_crlv_for_owner_and_reports_attachment(self):
        with self.app.app_context(), patch(
            "services.veiculo_service.get_jwt_identity",
            return_value=str(self.usuario_id),
        ):
            resposta, status = veiculo_upload_crlv(self.veiculo_id, self.arquivo())
            veiculo = db.session.get(Veiculo, self.veiculo_id)

            self.assertEqual(status, 201)
            self.assertTrue(resposta["veiculo"]["tem_crlv"])
            self.assertTrue(veiculo.crlv_arquivo_path)
            self.assertTrue(os.path.isfile(os.path.join(self.uploads.name, veiculo.crlv_arquivo_path)))

    def test_authenticated_route_accepts_the_crlv_file_without_ocr(self):
        with self.app.app_context():
            token = create_access_token(identity=str(self.usuario_id))

        resposta = self.client.post(
            f"/veiculos/{self.veiculo_id}/crlv",
            headers={"Authorization": f"Bearer {token}"},
            data={"arquivo": (BytesIO(b"%PDF-1.7\narquivo de teste"), "documento.pdf")},
            content_type="multipart/form-data",
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertTrue(resposta.json["veiculo"]["tem_crlv"])

    def test_upload_rejects_file_for_another_users_vehicle(self):
        with self.app.app_context(), patch(
            "services.veiculo_service.get_jwt_identity",
            return_value=str(self.outro_usuario_id),
        ):
            resposta, status = veiculo_upload_crlv(self.veiculo_id, self.arquivo())

            self.assertEqual(status, 404)
            self.assertEqual(resposta["error"], "Veículo não encontrado")
            self.assertEqual(os.listdir(self.uploads.name), [])

    def test_upload_rejects_unsupported_file_extension(self):
        with self.app.app_context(), patch(
            "services.veiculo_service.get_jwt_identity",
            return_value=str(self.usuario_id),
        ):
            resposta, status = veiculo_upload_crlv(self.veiculo_id, self.arquivo("documento.exe"))
            veiculo = db.session.get(Veiculo, self.veiculo_id)

            self.assertEqual(status, 400)
            self.assertIn("Extensão não permitida", resposta["error"])
            self.assertIsNone(veiculo.crlv_arquivo_path)
            self.assertEqual(os.listdir(self.uploads.name), [])


if __name__ == "__main__":
    unittest.main()
