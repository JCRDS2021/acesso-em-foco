from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from inscricoes import services
from inscricoes.models import Estudante, Inscricao

DADOS = {
    "nome_completo": "Maria da Silva",
    "email": "maria@exemplo.com",
    "whatsapp": "41912345678",
    "data_nascimento": "2008-05-20",
    "escola_origem": "Colégio Central",
}


def matricular(email="maria@exemplo.com"):
    insc = services.iniciar_inscricao(2027)
    services.concluir_inscricao(insc, {**DADOS, "email": email})
    return insc


@override_settings(TURMA_ANO_ATUAL=2027, FALTAS_PARA_ALERTA=3)
class PainelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.coord = User.objects.create_user("coord", password="senha-forte-123", is_staff=True)
        self.comum = User.objects.create_user("comum", password="senha-forte-123")

    # --- acesso ---
    def test_anonimo_vai_para_login(self):
        for nome in ("resumo", "estudantes", "chamada"):
            r = self.client.get(reverse(f"painel:{nome}"))
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("painel:login"), r["Location"])

    def test_usuario_sem_permissao_nao_acessa(self):
        self.client.force_login(self.comum)
        r = self.client.get(reverse("painel:resumo"))
        self.assertEqual(r.status_code, 302)

    def test_login_da_coordenacao(self):
        r = self.client.post(reverse("painel:login"), {"username": "coord", "password": "senha-forte-123"})
        self.assertRedirects(r, reverse("painel:resumo"), fetch_redirect_response=False)

    # --- telas ---
    def test_resumo_mostra_indicadores(self):
        services.iniciar_inscricao(2027)  # abandonada
        matricular()
        self.client.force_login(self.coord)
        r = self.client.get(reverse("painel:resumo"))
        self.assertContains(r, "50")  # conversão 1 de 2
        self.assertContains(r, "Taxa de conversão")

    def test_lista_busca_e_filtra(self):
        matricular("a@exemplo.com")
        self.client.force_login(self.coord)
        self.assertContains(self.client.get(reverse("painel:estudantes"), {"q": "maria"}), "Maria da Silva")
        self.assertNotContains(self.client.get(reverse("painel:estudantes"), {"q": "zzz"}), "Maria da Silva")
        self.assertNotContains(self.client.get(reverse("painel:estudantes"), {"situacao": "desistente"}), "Maria da Silva")

    def test_detalhe_e_alterar_situacao(self):
        insc = matricular()
        self.client.force_login(self.coord)
        self.assertContains(self.client.get(reverse("painel:estudante", args=[insc.pk])), "wa.me/5541912345678")
        self.client.post(reverse("painel:alterar_situacao", args=[insc.pk]), {"situacao": "desistente"})
        insc.refresh_from_db()
        self.assertEqual(insc.situacao_curso, Inscricao.Situacao.DESISTENTE)

    def test_alterar_situacao_exige_post(self):
        insc = matricular()
        self.client.force_login(self.coord)
        self.assertEqual(self.client.get(reverse("painel:alterar_situacao", args=[insc.pk])).status_code, 405)

    def test_excluir_apaga_em_cascata(self):
        insc = matricular()
        services.registrar_participacao(insc, date.today(), True)
        self.client.force_login(self.coord)
        self.client.post(reverse("painel:excluir_estudante", args=[insc.pk]))
        self.assertEqual(Estudante.objects.count(), 0)
        self.assertEqual(Inscricao.objects.filter(pk=insc.pk).count(), 0)

    # --- chamada ---
    def test_chamada_salva_presentes_e_faltosos(self):
        a, b = matricular("a@exemplo.com"), matricular("b@exemplo.com")
        self.client.force_login(self.coord)
        dia = date.today().isoformat()
        self.client.post(reverse("painel:chamada"), {"data": dia, "presente": [str(a.pk)]})
        self.assertTrue(a.participacoes.get().presente)
        self.assertFalse(b.participacoes.get().presente)

    def test_chamada_data_futura_e_recusada(self):
        a = matricular()
        self.client.force_login(self.coord)
        futuro = (date.today() + timedelta(days=3)).isoformat()
        self.client.post(reverse("painel:chamada"), {"data": futuro, "presente": [str(a.pk)]})
        self.assertEqual(a.participacoes.count(), 0)

    def test_alerta_aparece_no_resumo_apos_faltas_seguidas(self):
        a = matricular()
        for i in range(3):
            services.registrar_participacao(a, date.today() - timedelta(days=i * 7), False)
        self.client.force_login(self.coord)
        r = self.client.get(reverse("painel:resumo"))
        self.assertContains(r, "Maria da Silva")
        self.assertEqual(r.context["ind"]["em_risco"], 1)
