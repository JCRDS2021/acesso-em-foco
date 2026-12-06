"""Camada de regras de negócio.

As telas (views) chamam estas funções; elas não conhecem HTML.
Assim as regras podem ser testadas sozinhas.
"""
import re
from datetime import date

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Estudante, Inscricao, Participacao

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ErroDeRegra(Exception):
    """Erro de regra de negócio. `erros` é um dict {campo: mensagem}."""

    def __init__(self, erros):
        super().__init__(erros)
        self.erros = erros


# ---------- utilidades ----------

def normalizar_whatsapp(valor):
    """Deixa só dígitos e remove o código do país (55), se vier."""
    digitos = re.sub(r"\D", "", valor or "")
    if digitos.startswith("55") and len(digitos) in (12, 13):
        digitos = digitos[2:]
    return digitos


def calcular_idade(nascimento, hoje=None):
    hoje = hoje or date.today()
    return hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))


# ---------- inscrição ----------

def iniciar_inscricao(ano_turma=None):
    """Registra que alguém abriu o formulário (base da taxa de conversão)."""
    return Inscricao.objects.create(ano_turma=ano_turma or settings.TURMA_ANO_ATUAL)


def validar_dados_estudante(dados, ano_turma, hoje=None):
    """Valida e devolve (dados_limpos, erros). Não grava nada."""
    erros = {}
    limpos = {
        "nome_completo": " ".join((dados.get("nome_completo") or "").split()),
        "email": (dados.get("email") or "").strip().lower(),
        "whatsapp": normalizar_whatsapp(dados.get("whatsapp")),
        "escola_origem": " ".join((dados.get("escola_origem") or "").split()),
        "data_nascimento": None,
    }

    if len(limpos["nome_completo"].split()) < 2:
        erros["nome_completo"] = "Informe nome e sobrenome."
    if not EMAIL_RE.match(limpos["email"]):
        erros["email"] = "Informe um e-mail válido."
    if len(limpos["whatsapp"]) not in (10, 11):
        erros["whatsapp"] = "Informe o WhatsApp com DDD, ex.: (41) 91234-5678."
    if not limpos["escola_origem"]:
        erros["escola_origem"] = "Informe a escola onde você estuda ou estudou."

    nascimento = dados.get("data_nascimento")
    if isinstance(nascimento, str):
        try:
            nascimento = date.fromisoformat(nascimento)
        except ValueError:
            nascimento = None
    if not nascimento:
        erros["data_nascimento"] = "Informe a data de nascimento."
    else:
        limpos["data_nascimento"] = nascimento
        if nascimento > (hoje or date.today()):
            erros["data_nascimento"] = "A data de nascimento não pode ser no futuro."
        elif calcular_idade(nascimento, hoje) < settings.IDADE_MINIMA:
            erros["data_nascimento"] = f"A idade mínima para se inscrever é {settings.IDADE_MINIMA} anos."

    if "email" not in erros and Inscricao.objects.filter(
        estudante__email=limpos["email"], ano_turma=ano_turma, status=Inscricao.Status.CONCLUIDA
    ).exists():
        erros["email"] = "Este e-mail já está inscrito nesta turma."

    return limpos, erros


@transaction.atomic
def concluir_inscricao(inscricao, dados, hoje=None):
    """Valida os dados e, se tudo estiver certo, grava o estudante e conclui a inscrição."""
    if inscricao.status == Inscricao.Status.CONCLUIDA:
        raise ErroDeRegra({"__all__": "Esta inscrição já foi concluída."})

    limpos, erros = validar_dados_estudante(dados, inscricao.ano_turma, hoje)
    if erros:
        raise ErroDeRegra(erros)

    try:
        with transaction.atomic():
            estudante, criado = Estudante.objects.get_or_create(
                email=limpos["email"],
                defaults={k: v for k, v in limpos.items() if k != "email"},
            )
            if not criado:  # estudante de outra turma: atualiza contatos
                for campo in ("nome_completo", "whatsapp", "data_nascimento", "escola_origem"):
                    setattr(estudante, campo, limpos[campo])
                estudante.save()
            inscricao.estudante = estudante
            inscricao.status = Inscricao.Status.CONCLUIDA
            inscricao.situacao_curso = Inscricao.Situacao.ATIVO
            inscricao.concluida_em = timezone.now()
            inscricao.save()
    except IntegrityError:
        raise ErroDeRegra({"email": "Este e-mail já está inscrito nesta turma."})
    return inscricao.estudante


# ---------- participação ----------

def registrar_participacao(inscricao, data_aula, presente, hoje=None):
    if inscricao.status != Inscricao.Status.CONCLUIDA:
        raise ErroDeRegra({"__all__": "Só inscrições concluídas têm participação."})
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


# ---------- indicadores ----------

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


def faltas_consecutivas(inscricao):
    """Quantas faltas seguidas o estudante tem nas aulas mais recentes."""
    total = 0
    for p in inscricao.participacoes.order_by("-data_aula"):
        if p.presente:
            break
        total += 1
    return total


def estudantes_em_risco(ano_turma=None):
    """Inscrições ativas com faltas seguidas >= limite. Devolve lista de (inscricao, faltas)."""
    ano = ano_turma or settings.TURMA_ANO_ATUAL
    ativas = Inscricao.objects.filter(
        ano_turma=ano, status=Inscricao.Status.CONCLUIDA, situacao_curso=Inscricao.Situacao.ATIVO
    ).select_related("estudante")
    resultado = []
    for insc in ativas:
        faltas = faltas_consecutivas(insc)
        if faltas >= settings.FALTAS_PARA_ALERTA:
            resultado.append((insc, faltas))
    return sorted(resultado, key=lambda x: -x[1])
