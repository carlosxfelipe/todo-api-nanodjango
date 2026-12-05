# Todo API — nanodjango + Django Ninja + Scalar + UV

API de Todos em arquivo único (`app.py`) construída com **nanodjango**, **Django Ninja**, **Scalar**, **Django CORS Headers** e **UV** (Python 3.14), espelhando 1:1 as rotas e contratos do exemplo em `backend/gota`.

## Estrutura

- `app.py` — Aplicação single-file completa (configuração Django, model `Todo` com `@app.admin`, seed via `post_migrate`, schemas Pydantic/Ninja, rotas `/todos`, `/health`, `/ping`, `/docs`, `/openapi.json` e redirect `/ -> /docs`).
- `migrations/` — Migrações geradas automaticamente pelo Django/nanodjango.
- `tests/test_api.py` — Testes automatizados cobrindo todas as rotas, filtros, validações e códigos HTTP.

## Como rodar

```bash
# Libera a porta 3000 se estiver ocupada e sobe o servidor (recomendado)
./run.sh

# Modo desenvolvimento (roda makemigrations, migrate, cria superuser na 1ª vez e sobe na porta 3000)
uv run python app.py

# Ou explicitamente via CLI do nanodjango
uv run nanodjango run app.py 0.0.0.0:3000

# Ou em modo produção (gunicorn)
uv run nanodjango serve app.py 0.0.0.0:3000
```

## Endpoints (1:1 com `backend/gota`)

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
- `GET /admin/` — Django Admin (extra do `nanodjango` com o model `Todo` registrado)

## Comandos úteis do nanodjango & qualidade

```bash
# Gerar / aplicar migrações manualmente
uv run nanodjango manage app.py makemigrations app
uv run nanodjango manage app.py migrate

# Checagem do Django
uv run nanodjango manage app.py check

# Converter o script único para um projeto Django completo (opcional)
uv run nanodjango convert app.py ./exported_site --name=todo_site

# Testes, lint e formatação
uv run pytest
./fmt.sh
```
