from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from inscricoes.models import Inscricao


class SaudeTests(TestCase):
    def test_responde_ok_com_banco_disponivel(self):
        r = self.client.get(reverse("inscricoes:saude"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

    def test_responde_503_quando_banco_falha(self):
        with patch("inscricoes.views.connection.cursor", side_effect=OperationalError("fora do ar")):
            r = self.client.get(reverse("inscricoes:saude"))
        self.assertEqual(r.status_code, 503)

    def test_nao_cria_registros_nem_sessao(self):
        r = self.client.get(reverse("inscricoes:saude"))
        self.assertEqual(Inscricao.objects.count(), 0)
        self.assertNotIn("sessionid", r.cookies)
