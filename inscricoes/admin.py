from django.contrib import admin

from .models import Estudante, Inscricao, Participacao

admin.site.register(Estudante)
admin.site.register(Inscricao)
admin.site.register(Participacao)
