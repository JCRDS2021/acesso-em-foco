from django.db import models
from django.db.models import Q


class Estudante(models.Model):
    """Pessoa que se inscreveu no cursinho. Só guarda o mínimo necessário (LGPD)."""

    nome_completo = models.CharField("nome completo", max_length=150)
    email = models.EmailField("e-mail", unique=True)
    whatsapp = models.CharField("WhatsApp", max_length=15)  # só dígitos, com DDD
    data_nascimento = models.DateField("data de nascimento")
    escola_origem = models.CharField("escola de origem", max_length=150)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome_completo"]

    def __str__(self):
        return self.nome_completo


class Inscricao(models.Model):
    class Status(models.TextChoices):
        INICIADA = "iniciada", "Iniciada"
        CONCLUIDA = "concluida", "Concluída"

    class Situacao(models.TextChoices):
        ATIVO = "ativo", "Ativo"
        DESISTENTE = "desistente", "Desistente"
        CONCLUINTE = "concluinte", "Concluinte"

    # Fica vazio enquanto a inscrição está só "iniciada" (alimenta a taxa de conversão)
    estudante = models.ForeignKey(
        Estudante, null=True, blank=True, on_delete=models.CASCADE, related_name="inscricoes"
    )
    ano_turma = models.PositiveSmallIntegerField("ano da turma")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.INICIADA)
    iniciada_em = models.DateTimeField(auto_now_add=True)
    concluida_em = models.DateTimeField(null=True, blank=True)
    situacao_curso = models.CharField(
        "situação no curso", max_length=10, choices=Situacao.choices, blank=True
    )

    class Meta:
        verbose_name = "inscrição"
        verbose_name_plural = "inscrições"
        constraints = [
            # Só uma inscrição concluída por estudante em cada turma
            models.UniqueConstraint(
                fields=["estudante", "ano_turma"],
                condition=Q(status="concluida"),
                name="uma_inscricao_concluida_por_turma",
            ),
        ]

    def __str__(self):
        return f"{self.estudante or 'anônima'} — turma {self.ano_turma} ({self.status})"


class Participacao(models.Model):
    """Presença de um estudante em uma aula."""

    inscricao = models.ForeignKey(Inscricao, on_delete=models.CASCADE, related_name="participacoes")
    data_aula = models.DateField("data da aula")
    presente = models.BooleanField(default=True)

    class Meta:
        verbose_name = "participação"
        verbose_name_plural = "participações"
        ordering = ["-data_aula"]
        constraints = [
            models.UniqueConstraint(fields=["inscricao", "data_aula"], name="uma_participacao_por_aula"),
        ]

    def __str__(self):
        return f"{self.inscricao.estudante} — {self.data_aula} ({'presente' if self.presente else 'faltou'})"
