import unittest
from datetime import date
from unittest.mock import patch

from flask import Flask
from sqlalchemy import inspect, text

from database import db
from database.models.leitura_quilometragem import LeituraQuilometragem
from database.models.usuario import Usuario
from database.models.veiculo import Veiculo
from services.abastecimento_service import abastecimento_criar, quilometragem_atualizar
from database.migrations import atualizar_esquema_existente
from services.manutencao_service import manutencao_criar
from services.notificacao_service import notificacoes_listar


class ManutencaoRetroativaTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            SECRET_KEY="test",
        )
        db.init_app(self.app)
        with self.app.app_context():
            db.create_all()
            usuario = Usuario(nome="Teste", email="teste@example.com", senha="hash")
            db.session.add(usuario)
            db.session.flush()
            veiculo = Veiculo(
                usuario_id=usuario.id,
                placa="ABC1D23",
                renavam="12345678901",
                marca="Fiat",
                modelo="Mobi",
                marca_modelo="Fiat Mobi",
                ano_modelo=2017,
                cor="Vermelho",
                km_atual=49000,
            )
            db.session.add(veiculo)
            db.session.commit()
            self.usuario_id = usuario.id
            self.veiculo_id = veiculo.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def test_historical_service_saves_date_without_lowering_current_odometer(self):
        dados = {
            "veiculo_id": self.veiculo_id,
            "tipo_manutencao": "Troca de óleo",
            "programada_tipo": "oleo",
            "oleo_tipo": "5W-30",
            "filtro_ar_trocado": True,
            "filtro_oleo_trocado": True,
            "filtro_cabine_trocado": False,
            "filtro_combustivel_trocado": False,
            "periodicidade_km": 5000,
            "data_manutencao": "2024-02-10",
            "km_manutencao": 45000,
            "valor": 350,
        }
        with self.app.app_context(), \
                patch("services.manutencao_service.get_jwt_identity", return_value=str(self.usuario_id)), \
                patch("services.manutencao_service.bloquear_se_trial_expirado", return_value=None):
            resposta, status = manutencao_criar(dados)
            veiculo = db.session.get(Veiculo, self.veiculo_id)

        self.assertEqual(status, 201)
        self.assertEqual(resposta["manutencao"]["data_manutencao"], "2024-02-10")
        self.assertEqual(resposta["manutencao"]["km_manutencao"], 45000)
        self.assertEqual(veiculo.km_atual, 49000)

    def test_programmed_alerts_require_real_service_history(self):
        with self.app.app_context(), \
                patch("services.notificacao_service.get_jwt_identity", return_value=str(self.usuario_id)), \
                patch("services.manutencao_service.get_jwt_identity", return_value=str(self.usuario_id)), \
                patch("services.manutencao_service.bloquear_se_trial_expirado", return_value=None):
            vazio, _ = notificacoes_listar()
            manutencao_criar({
                "veiculo_id": self.veiculo_id,
                "tipo_manutencao": "Troca de óleo",
                "programada_tipo": "oleo",
                "oleo_tipo": "5W-30",
                "periodicidade_km": 5000,
                "data_manutencao": "2024-02-10",
                "km_manutencao": 45000,
                "valor": 350,
            })
            atualizado, _ = notificacoes_listar()

        self.assertEqual(vazio["notificacoes"], [])
        self.assertEqual(len(atualizado["notificacoes"]), 1)
        self.assertIn("óleo se aproximando", atualizado["notificacoes"][0]["titulo"])

    def test_refueling_is_saved_and_odometer_updates_are_monotonic(self):
        with self.app.app_context(), \
                patch("services.abastecimento_service.get_jwt_identity", return_value=str(self.usuario_id)):
            resposta, status = abastecimento_criar(self.veiculo_id, {
                "data_abastecimento": date.today().isoformat(),
                "quantidade_litros": 32.5,
                "tipo_combustivel": "gasolina",
                "valor": 180,
            })
            self.assertEqual(status, 201)
            self.assertEqual(resposta["abastecimento"]["quantidade_litros"], 32.5)

            atualizacao, status = quilometragem_atualizar(self.veiculo_id, {"km": 50000})
            self.assertEqual(status, 200)
            self.assertEqual(atualizacao["km_atual"], 50000)
            leituras = db.session.query(LeituraQuilometragem).filter_by(veiculo_id=self.veiculo_id).all()
            self.assertEqual(len(leituras), 1)

            resposta, status = quilometragem_atualizar(self.veiculo_id, {"km": 49000})
            self.assertEqual(status, 400)
            self.assertIn("não pode ser menor", resposta["error"])


class MigrationTests(unittest.TestCase):
    def test_migration_adds_columns_and_preserves_existing_rows(self):
        app = Flask(__name__)
        app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            SECRET_KEY="test",
        )
        db.init_app(app)
        with app.app_context():
            db.session.execute(text("CREATE TABLE veiculos (id INTEGER PRIMARY KEY)"))
            db.session.execute(text("CREATE TABLE manutencoes (id INTEGER PRIMARY KEY)"))
            db.session.execute(text("INSERT INTO veiculos (id) VALUES (23)"))
            db.session.execute(text("INSERT INTO manutencoes (id) VALUES (41)"))
            db.session.commit()

            atualizar_esquema_existente()

            self.assertEqual(db.session.execute(text("SELECT id FROM veiculos")).scalar_one(), 23)
            self.assertEqual(db.session.execute(text("SELECT id FROM manutencoes")).scalar_one(), 41)
            veiculo_cols = {row["name"] for row in inspect(db.engine).get_columns("veiculos")}
            manutencao_cols = {row["name"] for row in inspect(db.engine).get_columns("manutencoes")}
            self.assertIn("chassi", veiculo_cols)
            self.assertIn("ipva_vencimento", veiculo_cols)
            self.assertIn("crlv_arquivo_path", veiculo_cols)
            self.assertIn("periodicidade_km", manutencao_cols)
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    unittest.main()
