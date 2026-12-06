from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_http_methods

from . import services
from .models import Inscricao

CAMPOS = ["nome_completo", "email", "whatsapp", "data_nascimento", "escola_origem"]
SESSAO_CHAVE = "inscricao_id"


def inicio(request):
    return render(request, "inscricoes/inicio.html", {"ano": settings.TURMA_ANO_ATUAL})


def _inscricao_da_sessao(request):
    """Reaproveita a inscrição iniciada na sessão (evita contar de novo a cada erro/refresh)."""
    pk = request.session.get(SESSAO_CHAVE)
    if pk:
        insc = Inscricao.objects.filter(pk=pk, status=Inscricao.Status.INICIADA).first()
        if insc:
            return insc
    insc = services.iniciar_inscricao()
    request.session[SESSAO_CHAVE] = insc.pk
    return insc


@require_http_methods(["GET", "POST"])
def inscrever(request):
    inscricao = _inscricao_da_sessao(request)
    valores = {c: "" for c in CAMPOS}
    erros = {}

    if request.method == "POST":
        # Honeypot: campo invisível que pessoas não preenchem, mas robôs sim.
        # Descarta sem avisar (para não ensinar o robô) e não conta na taxa de conversão.
        if request.POST.get("site_url"):
            inscricao.delete()
            request.session.pop(SESSAO_CHAVE, None)
            request.session["confirmacao_nome"] = "estudante"
            return redirect("inscricoes:confirmacao")

        valores = {c: request.POST.get(c, "").strip() for c in CAMPOS}
        try:
            services.concluir_inscricao(inscricao, valores)
        except services.ErroDeRegra as e:
            erros = e.erros
        else:
            request.session.pop(SESSAO_CHAVE, None)
            request.session["confirmacao_nome"] = valores["nome_completo"].split()[0]
            return redirect("inscricoes:confirmacao")

    status = 400 if erros else 200
    return render(
        request,
        "inscricoes/inscrever.html",
        {"valores": valores, "erros": erros, "ano": inscricao.ano_turma, "idade_minima": settings.IDADE_MINIMA},
        status=status,
    )


def confirmacao(request):
    nome = request.session.get("confirmacao_nome")
    if not nome:
        return redirect("inscricoes:inicio")
    return render(request, "inscricoes/confirmacao.html", {"nome": nome})


def offline(request):
    """Tela mostrada pelo service worker quando não há internet."""
    return render(request, "inscricoes/offline.html")


def service_worker(request):
    """Serve o service worker na raiz do site (precisa estar na raiz para controlar todas as telas)."""
    resposta = HttpResponse(render_to_string("sw.js"), content_type="application/javascript")
    resposta["Cache-Control"] = "no-cache"
    return resposta
