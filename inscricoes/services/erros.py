class ErroDeRegra(Exception):
    """Erro de regra de negócio. `erros` é um dict {campo: mensagem}."""

    def __init__(self, erros):
        super().__init__(erros)
        self.erros = erros
