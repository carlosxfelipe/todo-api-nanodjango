# Todo API — nanodjango + Django Ninja + Scalar + UV

API de Todos em arquivo único (`app.py`) construída com **nanodjango**, **Django Ninja**, **Scalar**, **Django CORS Headers** e **UV** (Python 3.14).

## Pré-requisitos

É necessário ter o **UV** instalado na máquina. Caso ainda não tenha:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Estrutura

- `app.py` — Aplicação single-file completa (configuração Django, model `Todo` com `@app.admin`, seed inicial via `post_migrate`, schemas Pydantic/Ninja, rotas `/todos`, `/health`, `/ping`, `/docs`, `/openapi.json` e redirect `/` → `/docs`).
- `migrations/` — Migrações geradas pelo Django/nanodjango.
- `tests/test_api.py` — Testes automatizados cobrindo todas as rotas, filtros, validações e códigos HTTP.
- `run.sh` — Script para liberar a porta `3000` (se estiver ocupada) e subir o servidor.
- `fmt.sh` — Script de formatação e lint (`ruff` e `shfmt`).

## Como rodar

1. Instale as dependências e crie o ambiente virtual com o UV:

```bash
uv sync
```

2. Inicie o projeto com o script auxiliar (ele libera a porta `3000` caso esteja em uso e sobe o servidor):

```bash
./run.sh
```

> Na primeira execução em modo de desenvolvimento, o `nanodjango` aplica as migrações, popula os itens iniciais e cria automaticamente um superusuário para o `/admin/`.

### Outras formas de executar

Diretamente via Python:

```bash
uv run python app.py
```

Explicitamente pela CLI do `nanodjango`:

```bash
uv run nanodjango run app.py 0.0.0.0:3000
```

Em modo produção (Gunicorn):

```bash
uv run nanodjango serve app.py 0.0.0.0:3000
```

## Endpoints

- `GET /` — Redireciona (`302`) para `/docs`
- `GET /docs` — Documentação interativa **Scalar** (layout `classic`)
- `GET /openapi.json` — Especificação OpenAPI
- `GET /todos` — Lista todos (filtros opcionais: `?done=true|false` e `?priority=low|normal|high`)
- `GET /todos/{id}` — Busca um todo por ID (`404` se não existir)
- `POST /todos` — Cria um todo (`201`)
- `PUT /todos/{id}` — Substitui um todo completo
- `PATCH /todos/{id}` — Atualiza parcialmente um todo
- `DELETE /todos/{id}` — Remove um todo (`204`)
- `GET /health` — Status de saúde, uptime e versão do Python
- `GET /ping` — Resposta `text/plain` (`pong`)
- `GET /admin/` — Django Admin com o model `Todo` registrado

## Comandos úteis

Rodar os testes:

```bash
uv run pytest -v
```

Formatar e validar código e scripts:

```bash
./fmt.sh
```

Checagem do Django:

```bash
uv run nanodjango manage app.py check
```

Gerar e aplicar migrações manualmente:

```bash
uv run nanodjango manage app.py makemigrations app
```

```bash
uv run nanodjango manage app.py migrate
```

Converter o script único para um projeto Django completo:

```bash
uv run nanodjango convert app.py ./exported_site --name=todo_site
```
