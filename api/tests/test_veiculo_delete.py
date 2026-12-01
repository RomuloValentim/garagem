import unittest
from datetime import date

from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from sqlalchemy import select

from database import (
    Abastecimento,
    LeituraQuilometragem,
    Manutencao,
    Pneu,
    Sinistro,
    SinistroFoto,
    Usuario,
    Veiculo,
    db,
)
from routes import veiculo_bp


class VeiculoDeleteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            SECRET_KEY="test",
            JWT_SECRET_KEY="vehicle-delete-tests-secret-key-32-chars",
        )
        db.init_app(self.app)
        JWTManager(self.app)
        self.app.register_blueprint(veiculo_bp)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            dono = Usuario(nome="Dono", email="dono@example.com", senha="hash")
            outro = Usuario(nome="Outro", email="outro@example.com", senha="hash")
            db.session.add_all([dono, outro])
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
            db.session.flush()
            db.session.add_all([
                Pneu(veiculo_id=veiculo.id, posicao="Dianteiro esquerdo"),
                Manutencao(
                    veiculo_id=veiculo.id,
                    tipo_manutencao="Revisão",
                    km_manutencao=10000,
                ),
                Abastecimento(
                    veiculo_id=veiculo.id,
                    data_abastecimento=date.today(),
                    quantidade_litros=30,
                    tipo_combustivel="gasolina",
                    valor=150,
                ),
                LeituraQuilometragem(
                    veiculo_id=veiculo.id,
                    km=10000,
                    data_leitura=date.today(),
                    origem="teste",
                ),
            ])
            sinistro = Sinistro(
                veiculo_id=veiculo.id,
                tipo="Outro",
                data_ocorrido=date.today(),
            )
            db.session.add(sinistro)
            db.session.flush()
            db.session.add(SinistroFoto(sinistro_id=sinistro.id, caminho_arquivo="sinistros/foto.jpg"))
            db.session.commit()
            self.usuario_id = dono.id
            self.outro_usuario_id = outro.id
            self.veiculo_id = veiculo.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def token(self, usuario_id):
        with self.app.app_context():
            return create_access_token(identity=str(usuario_id))

    def test_owner_can_delete_vehicle_and_associated_records(self):
        response = self.client.delete(
            f"/veiculos/{self.veiculo_id}",
            headers={"Authorization": f"Bearer {self.token(self.usuario_id)}"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["msg"], "Veículo removido!")
        with self.app.app_context():
            for model in (Veiculo, Pneu, Manutencao, Abastecimento, LeituraQuilometragem, Sinistro, SinistroFoto):
                self.assertEqual(
                    db.session.execute(select(model)).scalars().all(),
                    [],
                    f"{model.__name__} should be removed with its vehicle",
                )

    def test_user_cannot_delete_another_users_vehicle(self):
        response = self.client.delete(
            f"/veiculos/{self.veiculo_id}",
            headers={"Authorization": f"Bearer {self.token(self.outro_usuario_id)}"},
        )

        self.assertEqual(response.status_code, 404)
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Veiculo, self.veiculo_id))

    def test_delete_requires_authentication(self):
        response = self.client.delete(f"/veiculos/{self.veiculo_id}")

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
