"""Indicadores de conversão e permanência."""
from django.conf import settings

from ..models import Inscricao
from .participacao import estudantes_em_risco


def _percentual(parte, total):
    return round(parte * 100 / total, 1) if total else None


def indicadores(ano_turma=None):
    ano = ano_turma or settings.TURMA_ANO_ATUAL
    base = Inscricao.objects.filter(ano_turma=ano)
    iniciadas = base.count()  # toda inscrição criada foi iniciada
    concluidas = base.filter(status=Inscricao.Status.CONCLUIDA)
    matriculados = concluidas.count()
    desistentes = concluidas.filter(situacao_curso=Inscricao.Situacao.DESISTENTE).count()
    return {
        "ano": ano,
        "iniciadas": iniciadas,
        "concluidas": matriculados,
        "desistentes": desistentes,
        "ativos": matriculados - desistentes,
        "taxa_conversao": _percentual(matriculados, iniciadas),
        "taxa_permanencia": _percentual(matriculados - desistentes, matriculados),
        "em_risco": len(estudantes_em_risco(ano)),
    }
