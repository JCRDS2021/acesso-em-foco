from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "painel"

urlpatterns = [
    path("", views.resumo, name="resumo"),
    path("entrar/", auth_views.LoginView.as_view(template_name="painel/login.html"), name="login"),
    path("sair/", auth_views.LogoutView.as_view(), name="logout"),
    path("estudantes/", views.estudantes, name="estudantes"),
    path("estudantes/<int:pk>/", views.estudante_detalhe, name="estudante"),
    path("estudantes/<int:pk>/situacao/", views.alterar_situacao, name="alterar_situacao"),
    path("estudantes/<int:pk>/excluir/", views.excluir_estudante, name="excluir_estudante"),
    path("chamada/", views.chamada, name="chamada"),
]
