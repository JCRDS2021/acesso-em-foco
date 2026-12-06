from django.urls import path

from . import views

app_name = "inscricoes"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("inscricao/", views.inscrever, name="inscrever"),
    path("inscricao/confirmacao/", views.confirmacao, name="confirmacao"),
    path("saude/", views.saude, name="saude"),
    path("offline/", views.offline, name="offline"),
    path("sw.js", views.service_worker, name="service_worker"),
]
