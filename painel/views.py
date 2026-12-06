from datetime import date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from inscricoes import services
from inscricoes.models import Estudante, Inscricao

# Só a coordenação (usuários com is_staff) acessa o painel.
coordenacao = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="painel:login")


def _concluidas(ano):
    return Inscricao.objects.filter(
        ano_turma=ano, status=Inscricao.Status.CONCLUIDA
    ).select_related("estudante")


@coordenacao
def resumo(request):
    ind = services.indicadores()
    return render(request, "painel/resumo.html", {"ind": ind, "em_risco": services.estudantes_em_risco()})


@coordenacao
def estudantes(request):
    ano = settings.TURMA_ANO_ATUAL
    q = request.GET.get("q", "").strip()
    situacao = request.GET.get("situacao", "")
    lista = _concluidas(ano).order_by("estudante__nome_completo")
    if q:
        lista = lista.filter(Q(estudante__nome_completo__icontains=q) | Q(estudante__email__icontains=q))
    if situacao in Inscricao.Situacao.values:
        lista = lista.filter(situacao_curso=situacao)
    em_risco = {i.pk for i, _ in services.estudantes_em_risco(ano)}
    return render(request, "painel/estudantes.html", {
        "inscricoes": lista, "q": q, "situacao": situacao, "em_risco": em_risco,
        "situacoes": Inscricao.Situacao.choices, "ano": ano,
    })


@coordenacao
def estudante_detalhe(request, pk):
    insc = get_object_or_404(_concluidas(settings.TURMA_ANO_ATUAL), pk=pk)
    return render(request, "painel/estudante_detalhe.html", {
        "insc": insc,
        "estudante": insc.estudante,
        "participacoes": insc.participacoes.all()[:30],
        "faltas": services.faltas_consecutivas(insc),
        "situacoes": Inscricao.Situacao.choices,
        "whatsapp_link": "https://wa.me/55" + insc.estudante.whatsapp,
    })


@coordenacao
@require_POST
def alterar_situacao(request, pk):
    insc = get_object_or_404(_concluidas(settings.TURMA_ANO_ATUAL), pk=pk)
    try:
        services.alterar_situacao(insc, request.POST.get("situacao", ""))
    except services.ErroDeRegra as e:
        messages.error(request, " ".join(e.erros.values()))
    else:
        messages.success(request, "Situação atualizada.")
    return redirect("painel:estudante", pk=pk)


@coordenacao
@require_POST
def excluir_estudante(request, pk):
    """Atende pedido do estudante de apagar seus dados (exclusão em cascata)."""
    insc = get_object_or_404(_concluidas(settings.TURMA_ANO_ATUAL), pk=pk)
    nome = insc.estudante.nome_completo
    insc.estudante.delete()
    messages.success(request, f"Dados de {nome} excluídos.")
    return redirect("painel:estudantes")


@coordenacao
def chamada(request):
    """Registra presença de todos os ativos em uma data."""
    ano = settings.TURMA_ANO_ATUAL
    texto = request.POST.get("data") or request.GET.get("data") or ""
    try:
        dia = date.fromisoformat(texto) if texto else date.today()
    except ValueError:
        dia = date.today()
    ativas = list(
        _concluidas(ano).filter(situacao_curso=Inscricao.Situacao.ATIVO).order_by("estudante__nome_completo")
    )

    if request.method == "POST":
        marcados = set(request.POST.getlist("presente"))
        try:
            for insc in ativas:
                services.registrar_participacao(insc, dia, str(insc.pk) in marcados)
        except services.ErroDeRegra as e:
            messages.error(request, " ".join(e.erros.values()))
        else:
            messages.success(request, f"Chamada de {dia:%d/%m/%Y} salva.")
            return redirect(f"{request.path}?data={dia.isoformat()}")

    ja_registrados = dict(
        Inscricao.objects.filter(pk__in=[i.pk for i in ativas], participacoes__data_aula=dia)
        .values_list("pk", "participacoes__presente")
    )
    linhas = [{"insc": i, "presente": ja_registrados.get(i.pk, True)} for i in ativas]
    return render(request, "painel/chamada.html", {"linhas": linhas, "dia": dia, "hoje": date.today()})
