import unittest

from config import _url_banco


class DatabaseConfigTests(unittest.TestCase):
    def test_normalizes_render_postgres_url(self):
        url = "postgres://user:pass@host/database"

        self.assertEqual(
            _url_banco(url),
            "postgresql+psycopg://user:pass@host/database",
        )

    def test_normalizes_postgresql_url(self):
        url = "postgresql://user:pass@host/database"

        self.assertEqual(
            _url_banco(url),
            "postgresql+psycopg://user:pass@host/database",
        )

    def test_keeps_other_database_urls_unchanged(self):
        url = "sqlite:///local.db"

        self.assertEqual(_url_banco(url), url)
