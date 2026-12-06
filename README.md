# Acesso Em Foco

MVP web da **ONG Em Foco** (cursinho pré-vestibular gratuito para estudantes de escola pública). Resolve dois problemas:

1. **Captação**: inscrição rápida pelo celular, sem login.
2. **Evasão**: painel da coordenação com presença por aula, indicadores e alerta de estudantes em risco.

Alinhado ao ODS 4 (Educação de Qualidade), metas 4.3 e 4.5.

## Funcionalidades

- Inscrição pública em formulário curto, com validação por campo (e-mail, WhatsApp, idade mínima, duplicidade na mesma turma).
- Tela de confirmação informando que a ONG chamará pelo WhatsApp.
- Painel da coordenação (login): lista com busca e filtro, detalhe do estudante com botão de WhatsApp, chamada por data, alteração de situação (ativo/desistente/concluinte).
- Indicadores: **taxa de conversão** (inscrições concluídas ÷ iniciadas) e **taxa de permanência** (ativos ÷ matriculados).
- Alerta de evasão: estudantes ativos com N faltas seguidas (padrão 3).
- Exclusão de dados do estudante a pedido (LGPD), em cascata.
- PWA: instalável na tela inicial e com tela offline.

Fora do escopo: app nativo, chat interno, notificações push, pagamentos.

## Tecnologias

Python 3.12+ · Django 5.2 LTS · PostgreSQL (produção) / SQLite (desenvolvimento) · Bootstrap 5.3 (local) · WhiteNoise · Gunicorn.

## Pré-requisitos

Python 3.12 ou superior, `pip` e Git.

## Instalação (desenvolvimento)

```bash
git clone <url-do-repositorio> acesso-em-foco
cd acesso-em-foco
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python manage.py migrate
python manage.py createsuperuser # cria o usuário da coordenação
python manage.py runserver
```

Abra http://127.0.0.1:8000/ (público) e http://127.0.0.1:8000/painel/ (coordenação).

## Testes

```bash
python manage.py test
```

## Configuração (variáveis de ambiente)

| Variável | Para que serve | Padrão |
|---|---|---|
| `DJANGO_SECRET_KEY` | chave secreta (obrigatória em produção) | — |
| `DJANGO_DEBUG` | `True` só em desenvolvimento | `False` |
| `DJANGO_ALLOWED_HOSTS` | domínios aceitos, separados por vírgula | `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | origens https (ex.: `https://meusite.org`) | vazio |
| `DATABASE_URL` | `postgresql://usuario:senha@host:5432/banco` | SQLite local |
| `TURMA_ANO_ATUAL` | ano da turma aberta | `2027` |
| `IDADE_MINIMA` | idade mínima para inscrição | `14` |
| `FALTAS_PARA_ALERTA` | faltas seguidas que geram alerta | `3` |

## Implantação (produção)

1. Crie um banco PostgreSQL (ex.: Supabase, Neon ou o oferecido pela hospedagem) e copie a `DATABASE_URL`.
2. Em uma hospedagem Python (Render, Railway, Fly.io, PythonAnywhere etc.), defina as variáveis acima com `DJANGO_DEBUG=False`.
3. Comando de build: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
4. Comando de início: `gunicorn config.wsgi`
5. Crie o usuário da coordenação: `python manage.py createsuperuser`
6. Acesse por **HTTPS** (obrigatório para instalar o PWA).

Atenção: planos gratuitos de banco podem pausar por inatividade e não ter backup automático. Exporte os dados com regularidade (`python manage.py dumpdata inscricoes > backup.json`).

## Estrutura de pastas

```
config/        configurações e URLs do projeto
inscricoes/    modelos, regras de negócio (services.py), telas públicas
painel/        telas da coordenação (login, lista, chamada, indicadores)
templates/     HTML (base, inscricoes/, painel/, sw.js)
static/        CSS, JS, Bootstrap local, manifest e ícones do PWA
```

Camadas: apresentação (views + templates) → regras de negócio (`inscricoes/services.py`) → persistência (modelos Django).

## Fluxo de versionamento

- **GitFlow**: `main` (produção) · `develop` (integração) · `feature/*` · `fix/*` · `release/*` · `hotfix/*`.
- **Conventional Commits**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`.
- **SemVer**: tags `v0.1.0` a `v1.0.0`.

## Roadmap

- Lembretes automáticos de aula por WhatsApp.
- Exportação de relatórios (CSV).
- Gráfico de evolução de presença por mês.

## Autor e licença

Projeto acadêmico (ADS) desenvolvido para a ONG Em Foco. Defina a licença antes de tornar o repositório público.
