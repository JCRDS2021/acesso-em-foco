from django.test import TestCase
from django.urls import reverse


class PwaTests(TestCase):
    def test_service_worker_na_raiz_com_javascript(self):
        r = self.client.get("/sw.js")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/javascript")
        self.assertContains(r, "em-foco-v1")

    def test_service_worker_nao_guarda_painel(self):
        self.assertContains(self.client.get("/sw.js"), '"/painel"')

    def test_pagina_offline(self):
        self.assertContains(self.client.get(reverse("inscricoes:offline")), "sem internet")

    def test_home_aponta_para_manifest(self):
        self.assertContains(self.client.get("/"), "manifest.webmanifest")
