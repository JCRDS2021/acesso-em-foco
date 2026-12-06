"""Camada de regras de negócio.

As telas (views) chamam estas funções; elas não conhecem HTML.
Cada módulo cuida de um assunto; este arquivo reexporta tudo para que o resto do
projeto continue usando `from inscricoes import services`.
"""
from .erros import ErroDeRegra
from .indicadores import indicadores
from .inscricao import (
    calcular_idade,
    concluir_inscricao,
    iniciar_inscricao,
    normalizar_whatsapp,
    validar_dados_estudante,
)
from .participacao import (
    alterar_situacao,
    estudantes_em_risco,
    faltas_consecutivas,
    registrar_participacao,
)

__all__ = [
    "ErroDeRegra", "indicadores", "calcular_idade", "concluir_inscricao", "iniciar_inscricao",
    "normalizar_whatsapp", "validar_dados_estudante", "alterar_situacao", "estudantes_em_risco",
    "faltas_consecutivas", "registrar_participacao",
]
