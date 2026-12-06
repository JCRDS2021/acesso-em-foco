from django.test import TestCase, override_settings
from django.urls import reverse

from inscricoes.models import Estudante, Inscricao

DADOS = {
    "nome_completo": "Maria da Silva",
    "email": "maria@exemplo.com",
    "whatsapp": "(41) 91234-5678",
    "data_nascimento": "2008-05-20",
    "escola_origem": "Colégio Estadual Central",
}


@override_settings(TURMA_ANO_ATUAL=2027, IDADE_MINIMA=14)
class InscricaoPublicaTests(TestCase):
    def test_paginas_publicas_abrem(self):
        self.assertEqual(self.client.get(reverse("inscricoes:inicio")).status_code, 200)
        self.assertEqual(self.client.get(reverse("inscricoes:inscrever")).status_code, 200)

    def test_abrir_formulario_registra_inscricao_iniciada(self):
        self.client.get(reverse("inscricoes:inscrever"))
        self.assertEqual(Inscricao.objects.filter(status="iniciada").count(), 1)

    def test_recarregar_nao_duplica_inscricao_iniciada(self):
        self.client.get(reverse("inscricoes:inscrever"))
        self.client.get(reverse("inscricoes:inscrever"))
        self.assertEqual(Inscricao.objects.count(), 1)

    def test_envio_valido_conclui_e_mostra_confirmacao(self):
        self.client.get(reverse("inscricoes:inscrever"))
        r = self.client.post(reverse("inscricoes:inscrever"), DADOS, follow=True)
        self.assertRedirects(r, reverse("inscricoes:confirmacao"))
        self.assertContains(r, "WhatsApp")
        self.assertEqual(Estudante.objects.count(), 1)
        self.assertEqual(Inscricao.objects.get().status, "concluida")

    def test_erro_mantem_dados_e_mostra_campo(self):
        r = self.client.post(reverse("inscricoes:inscrever"), {**DADOS, "email": "invalido"})
        self.assertEqual(r.status_code, 400)
        self.assertContains(r, "Informe um e-mail válido", status_code=400)
        self.assertContains(r, 'value="Maria da Silva"', status_code=400)
        self.assertEqual(Estudante.objects.count(), 0)

    def test_confirmacao_sem_inscricao_volta_ao_inicio(self):
        r = self.client.get(reverse("inscricoes:confirmacao"))
        self.assertRedirects(r, reverse("inscricoes:inicio"))

    def test_nova_inscricao_apos_concluir_cria_nova_iniciada(self):
        self.client.post(reverse("inscricoes:inscrever"), DADOS)
        self.client.get(reverse("inscricoes:inscrever"))
        self.assertEqual(Inscricao.objects.filter(status="iniciada").count(), 1)

    def test_robo_que_preenche_campo_armadilha_nao_gera_cadastro(self):
        self.client.get(reverse("inscricoes:inscrever"))
        self.client.post(reverse("inscricoes:inscrever"), {**DADOS, "site_url": "http://spam.exemplo"})
        self.assertEqual(Estudante.objects.count(), 0)
        self.assertEqual(Inscricao.objects.count(), 0)  # nem infla a taxa de conversão
