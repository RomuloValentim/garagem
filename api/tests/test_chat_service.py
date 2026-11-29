import json
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from services import chat_service, config_service


class GeminiChatTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["GEMINI_API_KEY"] = "test-token"

    def test_builds_gemini_request_with_google_search_grounding(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"candidates":[]}'
        conteudo = [{"role": "user", "parts": [{"text": "Qual motor equipa o carro?"}]}]

        with self.app.app_context(), \
                patch.object(config_service, "obter", return_value="gemini-4-hydrogen"), \
                patch("services.chat_service.urllib.request.urlopen", return_value=response) as urlopen:
            chat_service._chamar_gemini("Instruções", conteudo)

        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent",
        )
        self.assertEqual(
            request.get_header("X-goog-api-key") or request.get_header("x-goog-api-key"),
            "test-token",
        )
        corpo = json.loads(request.data)
        self.assertEqual(corpo["system_instruction"], {"parts": [{"text": "Instruções"}]})
        self.assertEqual(corpo["contents"], conteudo)
        self.assertEqual(corpo["tools"], [{"google_search": {}}])
        self.assertEqual(
            corpo["generationConfig"],
            {
                "temperature": 0.4,
                "maxOutputTokens": 65536,
                "thinkingConfig": {"thinkingLevel": "low"},
            },
        )

    def test_gemini_history_uses_model_role_and_discards_leading_bot(self):
        conteudo = chat_service._montar_conteudo(
            [
                {"role": "bot", "text": "Resposta inicial a descartar"},
                {"role": "user", "text": "Pergunta anterior"},
                {"role": "bot", "text": "Resposta anterior"},
            ],
            "Pergunta atual",
        )

        self.assertEqual(
            conteudo,
            [
                {"role": "user", "parts": [{"text": "Pergunta anterior"}]},
                {"role": "model", "parts": [{"text": "Resposta anterior"}]},
                {"role": "user", "parts": [{"text": "Pergunta atual"}]},
            ],
        )

    def test_chat_responder_returns_grounding_sources_and_search_suggestions(self):
        resposta_gemini = {
            "candidates": [{
                "content": {"parts": [{"text": "O motor é o 1.0 turbo."}]},
                "groundingMetadata": {
                    "groundingChunks": [
                        {"web": {"uri": "https://montadora.example/manual", "title": "Manual oficial"}},
                        {"web": {"uri": "https://montadora.example/manual", "title": "Manual oficial"}},
                        {"web": {"uri": "http://inseguro.example", "title": "Link inseguro"}},
                    ],
                    "searchEntryPoint": {"renderedContent": "<div>Google Search suggestions</div>"},
                },
            }],
        }

        with self.app.app_context(), \
                patch.object(config_service, "obter", return_value="1"), \
                patch("services.chat_service.get_jwt_identity", return_value="7"), \
                patch("services.chat_service.db.session.get", return_value=object()), \
                patch("services.chat_service.bloquear_se_trial_expirado", return_value=None), \
                patch("services.chat_service._buscar_veiculo", return_value=object()), \
                patch("services.chat_service._limite_excedido", return_value=False), \
                patch("services.chat_service._dados_do_app", return_value={}), \
                patch("services.chat_service._instrucoes", return_value="Instruções"), \
                patch("services.chat_service._chamar_gemini", return_value=resposta_gemini), \
                patch("services.chat_service.db.session.add"), \
                patch("services.chat_service.db.session.commit"):
            resposta, status = chat_service.chat_responder({
                "mensagem": "Qual é o motor do meu carro?",
                "veiculo_id": 1,
            })

        self.assertEqual(status, 200)
        self.assertEqual(resposta["resposta"], "O motor é o 1.0 turbo.")
        self.assertEqual(resposta["fontes"], [{
            "titulo": "Manual oficial",
            "url": "https://montadora.example/manual",
        }])
        self.assertEqual(resposta["sugestoes_google"], "<div>Google Search suggestions</div>")

    def test_chat_responder_reports_empty_candidate_as_error(self):
        resposta_gemini = {
            "candidates": [{
                "content": {"parts": [{"text": "resumo interno", "thought": True}]},
                "finishReason": "MAX_TOKENS",
            }],
            "usageMetadata": {"thoughtsTokenCount": 1024},
        }

        with self.assertLogs(self.app.logger.name, level="WARNING") as logs:
            with self.app.app_context(), \
                    patch.object(config_service, "obter", return_value="1"), \
                    patch("services.chat_service.get_jwt_identity", return_value="7"), \
                    patch("services.chat_service.db.session.get", return_value=object()), \
                    patch("services.chat_service.bloquear_se_trial_expirado", return_value=None), \
                    patch("services.chat_service._buscar_veiculo", return_value=object()), \
                    patch("services.chat_service._limite_excedido", return_value=False), \
                    patch("services.chat_service._dados_do_app", return_value={}), \
                    patch("services.chat_service._instrucoes", return_value="Instruções"), \
                    patch("services.chat_service._chamar_gemini", return_value=resposta_gemini), \
                    patch("services.chat_service.db.session.add"), \
                    patch("services.chat_service.db.session.commit"):
                resposta, status = chat_service.chat_responder({
                    "mensagem": "Qual é a pressão recomendada dos pneus?",
                    "veiculo_id": 1,
                })

        self.assertEqual(status, 502)
        self.assertIn("error", resposta)
        self.assertNotIn("resumo interno", str(resposta))
        self.assertIn("finish_reason=MAX_TOKENS", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
