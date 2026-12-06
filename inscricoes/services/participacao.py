"""Regras de participação (presença) e alerta de evasão."""
from datetime import date

from django.conf import settings
from django.db.models import Prefetch

from ..models import Inscricao, Participacao
from .erros import ErroDeRegra


def registrar_participacao(inscricao, data_aula, presente, hoje=None):
    if inscricao.status != Inscricao.Status.CONCLUIDA:
        raise ErroDeRegra({"geral": "Só inscrições concluídas têm participação."})
    if data_aula > (hoje or date.today()):
        raise ErroDeRegra({"data_aula": "A data da aula não pode ser no futuro."})
    registro, _ = Participacao.objects.update_or_create(
        inscricao=inscricao, data_aula=data_aula, defaults={"presente": presente}
    )
    return registro


def alterar_situacao(inscricao, situacao):
    if situacao not in Inscricao.Situacao.values:
        raise ErroDeRegra({"situacao": "Situação inválida."})
    inscricao.situacao_curso = situacao
    inscricao.save(update_fields=["situacao_curso"])


def _contar_faltas_seguidas(participacoes_mais_recentes_primeiro):
    """Conta faltas seguidas a partir da aula mais recente, parando na primeira presença."""
    total = 0
    for p in participacoes_mais_recentes_primeiro:
        if p.presente:
            break
        total += 1
    return total


def faltas_consecutivas(inscricao):
    """Quantas faltas seguidas o estudante tem nas aulas mais recentes."""
    return _contar_faltas_seguidas(inscricao.participacoes.order_by("-data_aula"))


def estudantes_em_risco(ano_turma=None):
    """Inscrições ativas com faltas seguidas >= limite. Devolve lista de (inscricao, faltas).

    Usa prefetch_related: 2 consultas no total, em vez de 1 por estudante (problema N+1).
    """
    ano = ano_turma or settings.TURMA_ANO_ATUAL
    ativas = (
        Inscricao.objects.filter(
            ano_turma=ano, status=Inscricao.Status.CONCLUIDA, situacao_curso=Inscricao.Situacao.ATIVO
        )
        .select_related("estudante")
        .prefetch_related(
            Prefetch("participacoes", queryset=Participacao.objects.order_by("-data_aula"))
        )
    )
    resultado = []
    for insc in ativas:
        faltas = _contar_faltas_seguidas(insc.participacoes.all())  # usa o prefetch, sem nova consulta
        if faltas >= settings.FALTAS_PARA_ALERTA:
            resultado.append((insc, faltas))
    return sorted(resultado, key=lambda x: -x[1])
