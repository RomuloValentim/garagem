import base64
import json
import unittest
from email import policy
from email.parser import BytesParser
from urllib.parse import parse_qs
from unittest.mock import MagicMock, patch

from flask import Flask

from services import admin_service, email_service_2


class GmailApiEmailTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            ENV="production",
            GMAIL_CLIENT_ID="client-id",
            GMAIL_CLIENT_SECRET="client-secret",
            GMAIL_REFRESH_TOKEN="refresh-token",
            GMAIL_SENDER="garagem@example.com",
        )

    @staticmethod
    def _response(data):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(data).encode("utf-8")
        return response

    def test_refreshes_token_and_sends_encoded_email(self):
        token_response = self._response({"access_token": "access-token"})
        send_response = self._response({"id": "message-id"})

        with self.app.app_context(), patch(
            "services.email_service_2.urllib.request.urlopen",
            side_effect=[token_response, send_response],
        ) as urlopen:
            email_service_2.enviar_com_gmail_api(
                "destinatario@example.com",
                "Confirmação da conta",
                "Olá, confirme sua conta.",
            )

        token_request = urlopen.call_args_list[0].args[0]
        self.assertEqual(token_request.full_url, "https://oauth2.googleapis.com/token")
        self.assertEqual(token_request.get_method(), "POST")
        self.assertEqual(
            parse_qs(token_request.data.decode("utf-8")),
            {
                "client_id": ["client-id"],
                "client_secret": ["client-secret"],
                "refresh_token": ["refresh-token"],
                "grant_type": ["refresh_token"],
            },
        )

        gmail_request = urlopen.call_args_list[1].args[0]
        self.assertEqual(
            gmail_request.full_url,
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        )
        self.assertEqual(
            dict((key.lower(), value) for key, value in gmail_request.header_items())["authorization"],
            "Bearer access-token",
        )
        corpo_api = json.loads(gmail_request.data.decode("utf-8"))
        raw = base64.urlsafe_b64decode(corpo_api["raw"] + "=" * (-len(corpo_api["raw"]) % 4))
        mensagem = BytesParser(policy=policy.default).parsebytes(raw)
        self.assertEqual(mensagem["From"], "garagem@example.com")
        self.assertEqual(mensagem["To"], "destinatario@example.com")
        self.assertEqual(mensagem["Subject"], "Confirmação da conta")
        self.assertEqual(
            mensagem.get_content().replace("\r\n", "\n"),
            "Olá, confirme sua conta.\n",
        )

    def test_requires_oauth_credentials(self):
        self.app.config.pop("GMAIL_REFRESH_TOKEN")

        with self.app.app_context(), self.assertRaisesRegex(RuntimeError, "GMAIL_REFRESH_TOKEN"):
            email_service_2.enviar_com_gmail_api(
                "destinatario@example.com",
                "Assunto",
                "Mensagem",
            )

    def test_production_uses_gmail_api(self):
        with self.app.app_context(), patch.object(email_service_2, "enviar_com_gmail_api") as send:
            email_service_2.enviar_email("destinatario@example.com", "Assunto", "Mensagem")

        send.assert_called_once_with("destinatario@example.com", "Assunto", "Mensagem")

    def test_admin_reports_gmail_api_when_configured(self):
        with self.app.app_context():
            integracoes = admin_service.integracoes()

        self.assertEqual(integracoes["email"], "Gmail API")


if __name__ == "__main__":
    unittest.main()
