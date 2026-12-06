## Todo API (nanodjango)

API REST e aplicação web de gerenciamento de tarefas (**Todo API**) em arquivo único ([`app.py`](app.py)), construída com **nanodjango**, **Django Ninja**, **Inertia.js (`inertia-django`) + React + Tailwind**, banco **SQLite** e documentação interativa via **Scalar** + **OpenAPI**.

## Interface Web (Inertia + React) e Documentação (Scalar)

- **Frontend Inertia + React + Tailwind**: servido diretamente na rota raiz `GET /` via [`inertia-django`](https://github.com/inertiajs/inertia-django) + template [`templates/app.html`](templates/app.html), com componentes UI em React, tema claro/escuro, proteção CSRF nativa do Django e notificações flash via `django.contrib.messages`.
- **Pipeline Vite (dev e produção)**:
  - Em desenvolvimento (`npm run dev`), o servidor Django carrega os módulos com HMR diretamente do Vite (`VITE_DEV_SERVER=http://127.0.0.1:5173`).
  - Em produção ou execução direta (`npm run build` + `./run.sh`), [`app.py`](app.py) lê `static/build/manifest.json` e serve os assets estáticos compilados via Django/WhiteNoise.
- **Documentação interativa com Scalar**: servida em `/api/v1/docs` (`scalar-ninja`, layout `classic`) com especificação OpenAPI em `/api/v1/openapi.json` gerada automaticamente pelo **Django Ninja**, enquanto `/docs` redireciona (`302`) para `/api/v1/docs`.

## Pré-requisitos

- **Python** `>= 3.14` e **UV** ([astral.sh/uv](https://docs.astral.sh/uv/)):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

- **Node.js** `^22.18.0 || ^24.11.0 || >=26.0.0` (para assets do frontend Inertia/Vite)

## Como rodar após clonar

1. **Configure as variáveis de ambiente** _(opcional; defaults já configurados para desenvolvimento local)_:

```bash
cp .env.example .env
```

2. **Instale as dependências Python e crie o ambiente virtual**:

```bash
uv sync
```

3. **Instale as dependências do frontend**:

```bash
npm install
```

4. **Inicie a aplicação**:

- **Modo desenvolvimento completo** (servidor `nanodjango` + Vite com hot-reload):

```bash
npm run dev
```

- **Apenas servidor HTTP/API** (o `./run.sh` verifica e compila automaticamente os assets em `static/build/` caso faltem ou estejam desatualizados):

```bash
./run.sh
```

> Na primeira execução em modo de desenvolvimento, o `nanodjango` aplica as migrações, popula os 3 itens iniciais (`Update README badges`, `Review pull requests`, `Deploy release v2.0`) via `post_migrate` e cria automaticamente um superusuário para o `/admin/`.

- **Modo produção (Gunicorn)**:

```bash
npm run build
uv run nanodjango serve app.py 0.0.0.0:3000
```

Com a aplicação em execução:

- **Frontend (Inertia + React)**: `http://localhost:3000/`
- **Documentação interativa (Scalar)**: `http://localhost:3000/api/v1/docs` (ou `http://localhost:3000/docs`)
- **OpenAPI JSON**: `http://localhost:3000/api/v1/openapi.json`
- **Django Admin**: `http://localhost:3000/admin/`

## Rotas disponíveis

### Documentação (Scalar & OpenAPI)

| Método | Rota                   | Descrição                                            |
| ------ | ---------------------- | ---------------------------------------------------- |
| `GET`  | `/docs`                | Redireciona (`302`) para `/api/v1/docs`              |
| `GET`  | `/api/v1/docs`         | Interface interativa do Scalar                       |
| `GET`  | `/api/v1/openapi.json` | Especificação OpenAPI da v1 gerada pelo Django Ninja |

### API v1 (`/api/v1`)

| Método   | Rota                      | Descrição                                                                           |
| -------- | ------------------------- | ----------------------------------------------------------------------------------- |
| `GET`    | `/api/v1/todos`           | Lista todos os itens (filtros opcionais: `done`, `priority`)                        |
| `POST`   | `/api/v1/todos`           | Cria um novo item (`title` ≥ 3 chars; `priority` opcional: `low`, `normal`, `high`) |
| `GET`    | `/api/v1/todos/{todo_id}` | Busca um item pelo ID (`404` se não existir)                                        |
| `PUT`    | `/api/v1/todos/{todo_id}` | Substitui um item completo (`title`, `priority`, `done`)                            |
| `PATCH`  | `/api/v1/todos/{todo_id}` | Atualiza parcialmente um item (`title`, `priority`, `done`)                         |
| `DELETE` | `/api/v1/todos/{todo_id}` | Remove um item (`204 No Content`)                                                   |
| `GET`    | `/api/v1/health`          | Health check da aplicação, uptime e versão do Python                                |
| `GET`    | `/api/v1/ping`            | Resposta `text/plain` (`pong`)                                                      |

### Web & Sistema

| Método   | Rota                   | Descrição                                                       |
| -------- | ---------------------- | --------------------------------------------------------------- |
| `GET`    | `/`                    | Frontend do Todo App (Inertia + React + Tailwind)               |
| `POST`   | `/web/todos`           | Cria uma tarefa via Inertia e redireciona com flash message     |
| `PATCH`  | `/web/todos/{todo_id}` | Atualiza uma tarefa via Inertia e redireciona com flash message |
| `DELETE` | `/web/todos/{todo_id}` | Remove uma tarefa via Inertia e redireciona com flash message   |
| `GET`    | `/admin/`              | Django Admin com o model `Todo` registrado                      |

## Testes e verificação

```bash
uv run pytest -v
./fmt.sh
uv run nanodjango manage app.py check
npm run types:check
npm run build
```

## Estrutura e comandos extras

- [`app.py`](app.py) — Aplicação single-file completa (configuração Django + `inertia-django`, model `Todo`, seed inicial, schemas Django Ninja, rotas REST e views Inertia).
- [`templates/app.html`](templates/app.html) — Layout raiz do Inertia com carregamento dinâmico de assets Vite.
- [`resources/`](resources) — Código-fonte frontend (`resources/js/`, `resources/css/app.css`).
- [`migrations/`](migrations) — Migrações geradas pelo Django/nanodjango.
- [`tests/test_api.py`](tests/test_api.py) — Testes integrados cobrindo API REST, Inertia/CSRF/flash, Scalar e endpoints de sistema.
- [`run.sh`](run.sh) — Libera a porta `3000` (se ocupada), garante o build do frontend (quando necessário) e inicia o servidor.
- [`fmt.sh`](fmt.sh) — Lint e formatação de Python (`ruff`), e formatação de JS/TS/TSX/CSS/Markdown (`prettier`) e shell scripts (`shfmt`).

Comandos úteis do `nanodjango`:

```bash
uv run nanodjango manage app.py makemigrations app
uv run nanodjango manage app.py migrate
```

### Convertendo para um projeto Django completo

Caso o projeto cresça além do formato single-file, o `nanodjango` permite converter [`app.py`](app.py) automaticamente para a estrutura padrão de um projeto Django (`manage.py`, `models.py`, `views.py`, `urls.py`, `admin.py`, além de copiar `migrations/`, `templates/`, `static/` e o banco SQLite):

```bash
uv run nanodjango convert app.py ./exported_site --name=todo_site
```

Opções disponíveis no comando `convert`:

- `--name=<nome>`: define o nome do projeto passado ao `django-admin startproject` (padrão: `project`).
- `--template=<caminho_ou_url>`: usa um template customizado de projeto Django.
- `--delete`: remove o diretório de destino caso já exista antes de gerar o novo projeto.

> Código auxiliar que não for mapeado automaticamente para os módulos padrão é preservado em `unused.py` para integração manual (veja a documentação oficial: [Converting to a full Django project](https://docs.nanodjango.dev/en/latest/convert/)).

## Licença

Este projeto é open-source sob a licença [MIT](LICENSE.md).
