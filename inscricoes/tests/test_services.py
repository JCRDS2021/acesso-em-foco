from datetime import date, timedelta

from django.test import TestCase, override_settings

from inscricoes import services
from inscricoes.models import Estudante, Inscricao

HOJE = date(2027, 3, 10)
DADOS = {
    "nome_completo": "Maria da Silva",
    "email": "Maria@Exemplo.com",
    "whatsapp": "(41) 91234-5678",
    "data_nascimento": "2008-05-20",
    "escola_origem": "Colégio Estadual Central",
}


def inscricao_concluida(email="a@exemplo.com", ano=2027):
    insc = services.iniciar_inscricao(ano)
    dados = {**DADOS, "email": email}
    services.concluir_inscricao(insc, dados, hoje=HOJE)
    insc.refresh_from_db()
    return insc


class NormalizacaoTests(TestCase):
    def test_whatsapp_remove_mascara_e_codigo_do_pais(self):
        self.assertEqual(services.normalizar_whatsapp("+55 (41) 91234-5678"), "41912345678")

    def test_idade(self):
        self.assertEqual(services.calcular_idade(date(2008, 3, 11), HOJE), 18)
        self.assertEqual(services.calcular_idade(date(2008, 3, 10), HOJE), 19)


@override_settings(IDADE_MINIMA=14, TURMA_ANO_ATUAL=2027)
class InscricaoTests(TestCase):
    def test_iniciar_cria_inscricao_sem_estudante(self):
        insc = services.iniciar_inscricao()
        self.assertEqual(insc.status, Inscricao.Status.INICIADA)
        self.assertIsNone(insc.estudante)

    def test_concluir_grava_estudante_e_marca_ativo(self):
        insc = inscricao_concluida()
        self.assertEqual(insc.status, Inscricao.Status.CONCLUIDA)
        self.assertEqual(insc.situacao_curso, Inscricao.Situacao.ATIVO)
        self.assertEqual(insc.estudante.email, "a@exemplo.com")
        self.assertEqual(insc.estudante.whatsapp, "41912345678")
        self.assertIsNotNone(insc.concluida_em)

    def test_dados_incompletos_geram_erro_por_campo(self):
        insc = services.iniciar_inscricao()
        with self.assertRaises(services.ErroDeRegra) as ctx:
            services.concluir_inscricao(insc, {}, hoje=HOJE)
        for campo in ("nome_completo", "email", "whatsapp", "escola_origem", "data_nascimento"):
            self.assertIn(campo, ctx.exception.erros)
        self.assertEqual(Estudante.objects.count(), 0)

    def test_idade_minima(self):
        insc = services.iniciar_inscricao()
        dados = {**DADOS, "data_nascimento": "2020-01-01"}
        with self.assertRaises(services.ErroDeRegra) as ctx:
            services.concluir_inscricao(insc, dados, hoje=HOJE)
        self.assertIn("idade mínima", ctx.exception.erros["data_nascimento"])

    def test_data_futura(self):
        insc = services.iniciar_inscricao()
        dados = {**DADOS, "data_nascimento": "2030-01-01"}
        with self.assertRaises(services.ErroDeRegra) as ctx:
            services.concluir_inscricao(insc, dados, hoje=HOJE)
        self.assertIn("futuro", ctx.exception.erros["data_nascimento"])

    def test_email_duplicado_na_mesma_turma(self):
        inscricao_concluida("dup@exemplo.com")
        insc2 = services.iniciar_inscricao()
        with self.assertRaises(services.ErroDeRegra) as ctx:
            services.concluir_inscricao(insc2, {**DADOS, "email": "DUP@exemplo.com"}, hoje=HOJE)
        self.assertIn("email", ctx.exception.erros)

    def test_mesmo_email_em_outra_turma_e_permitido(self):
        inscricao_concluida("x@exemplo.com", ano=2026)
        insc = inscricao_concluida("x@exemplo.com", ano=2027)
        self.assertEqual(Estudante.objects.filter(email="x@exemplo.com").count(), 1)
        self.assertEqual(insc.estudante.inscricoes.count(), 2)

    def test_inscricao_nao_sobrescreve_dados_de_estudante_existente(self):
        original = inscricao_concluida("seguro@exemplo.com", ano=2026).estudante
        insc = services.iniciar_inscricao(2027)
        invasor = {**DADOS, "email": "seguro@exemplo.com", "nome_completo": "Pessoa Falsa", "whatsapp": "11999999999"}
        services.concluir_inscricao(insc, invasor, hoje=HOJE)
        original.refresh_from_db()
        self.assertEqual(original.nome_completo, "Maria da Silva")
        self.assertEqual(original.whatsapp, "41912345678")

    def test_nao_conclui_duas_vezes(self):
        insc = inscricao_concluida()
        with self.assertRaises(services.ErroDeRegra):
            services.concluir_inscricao(insc, DADOS, hoje=HOJE)


@override_settings(FALTAS_PARA_ALERTA=3, TURMA_ANO_ATUAL=2027)
class ParticipacaoEIndicadoresTests(TestCase):
    def test_nao_aceita_data_futura(self):
        insc = inscricao_concluida()
        with self.assertRaises(services.ErroDeRegra):
            services.registrar_participacao(insc, HOJE + timedelta(days=1), True, hoje=HOJE)

    def test_nao_aceita_inscricao_nao_concluida(self):
        insc = services.iniciar_inscricao()
        with self.assertRaises(services.ErroDeRegra):
            services.registrar_participacao(insc, HOJE, True, hoje=HOJE)

    def test_registro_repetido_atualiza_em_vez_de_duplicar(self):
        insc = inscricao_concluida()
        services.registrar_participacao(insc, HOJE, True, hoje=HOJE)
        services.registrar_participacao(insc, HOJE, False, hoje=HOJE)
        self.assertEqual(insc.participacoes.count(), 1)
        self.assertFalse(insc.participacoes.get().presente)

    def test_alerta_de_evasao_com_faltas_seguidas(self):
        risco = inscricao_concluida("risco@exemplo.com")
        ok = inscricao_concluida("ok@exemplo.com")
        for i in range(4):
            dia = HOJE - timedelta(days=i * 7)
            services.registrar_participacao(risco, dia, i == 3, hoje=HOJE)  # 3 faltas mais recentes
            services.registrar_participacao(ok, dia, True, hoje=HOJE)
        em_risco = services.estudantes_em_risco(2027)
        self.assertEqual([i.pk for i, _ in em_risco], [risco.pk])
        self.assertEqual(em_risco[0][1], 3)

    def test_alerta_de_evasao_usa_numero_fixo_de_consultas(self):
        for n in range(6):  # 6 estudantes com 3 faltas cada
            insc = inscricao_concluida(f"e{n}@exemplo.com")
            for i in range(3):
                services.registrar_participacao(insc, HOJE - timedelta(days=i * 7), False, hoje=HOJE)
        with self.assertNumQueries(2):  # não cresce com o número de estudantes
            self.assertEqual(len(services.estudantes_em_risco(2027)), 6)

    def test_presenca_interrompe_sequencia_de_faltas(self):
        insc = inscricao_concluida()
        services.registrar_participacao(insc, HOJE - timedelta(days=14), False, hoje=HOJE)
        services.registrar_participacao(insc, HOJE - timedelta(days=7), True, hoje=HOJE)
        services.registrar_participacao(insc, HOJE, False, hoje=HOJE)
        self.assertEqual(services.faltas_consecutivas(insc), 1)

    def test_indicadores(self):
        services.iniciar_inscricao(2027)  # iniciada e abandonada
        services.iniciar_inscricao(2027)  # idem
        a = inscricao_concluida("a@exemplo.com")
        inscricao_concluida("b@exemplo.com")
        services.alterar_situacao(a, Inscricao.Situacao.DESISTENTE)
        ind = services.indicadores(2027)
        self.assertEqual(ind["iniciadas"], 4)
        self.assertEqual(ind["concluidas"], 2)
        self.assertEqual(ind["taxa_conversao"], 50.0)
        self.assertEqual(ind["taxa_permanencia"], 50.0)

    def test_indicadores_sem_dados_nao_divide_por_zero(self):
        ind = services.indicadores(2027)
        self.assertIsNone(ind["taxa_conversao"])
        self.assertIsNone(ind["taxa_permanencia"])

    def test_situacao_invalida(self):
        insc = inscricao_concluida()
        with self.assertRaises(services.ErroDeRegra):
            services.alterar_situacao(insc, "inventada")
