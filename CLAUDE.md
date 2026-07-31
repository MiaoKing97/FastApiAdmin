# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

FastapiAdmin is a full-stack enterprise admin platform:
- **Backend**: FastAPI + SQLAlchemy 2.0 + Pydantic 2.x + Alembic (Python 3.10+)
- **Frontend Web**: Vue 3 + TypeScript + Element Plus + Vite (Node 20+)
- **Frontend App**: UniApp (H5 + mini-programs)
- **Database**: MySQL 8+ / PostgreSQL 14+ / SQLite 3.x
- **Cache**: Redis 6/7

## Commands

### Backend (run from `backend/` directory)

```bash
# Install dependencies (prefer uv)
uv sync
# or: pip install -r requirements.txt

# Start dev server (auto-initializes DB on first run)
uv run main.py run --env=dev
# or: python main.py run --env=dev

# Generate Alembic migration after model changes
uv run main.py revision --env=dev

# Apply migrations
uv run main.py upgrade --env=dev

# Lint and format
uv run ruff check
uv run ruff check --fix

# Run tests (from backend/)
pytest tests/
pytest tests/test_main.py::test_check_health  # single test
```

### Frontend Web (run from `frontend/web/` directory)

```bash
# Install dependencies
pnpm install

# Dev server (http://127.0.0.1:5173)
pnpm run dev

# Build for production
pnpm run build:pro

# Lint
pnpm run lint
pnpm run lint:eslint
pnpm run lint:prettier
pnpm run lint:stylelint

# Type check
pnpm run type-check

# Tests
pnpm run test
```

## Architecture

### Backend Structure

```
backend/
├── app/
│   ├── api/v1/           # API modules (versioned)
│   │   ├── module_system/    # Users, roles, menus, depts, dicts, tenants
│   │   ├── module_monitor/   # Online users, server metrics, cache
│   │   └── module_common/    # Shared endpoints (health, auth)
│   ├── core/             # Framework internals
│   │   ├── base_model.py     # MappedBase, ModelMixin (all models inherit)
│   │   ├── base_crud.py      # Generic CRUD operations
│   │   ├── database.py       # Async DB session management
│   │   ├── dependencies.py   # FastAPI dependencies (auth, permissions)
│   │   ├── permission.py     # RBAC + data scope filtering
│   │   ├── tenant.py         # Multi-tenancy support
│   │   └── middlewares.py    # CORS, logging, tenant context
│   ├── config/           # Settings (pydantic-settings)
│   │   └── setting.py      # All config via environment variables
│   ├── common/           # Shared utilities, enums, response helpers
│   ├── plugin/           # Extension modules (e.g., module_bailian)
│   └── scripts/          # Init scripts, data seeding
├── main.py               # CLI entry (typer): run, revision, upgrade
├── env/.env.dev          # Environment config (copy from .env.dev.example)
└── tests/                # pytest tests
```

**Module Pattern** (each business module in `api/v1/module_*`):
- `controller.py` — HTTP routes (FastAPI routers)
- `service.py` — Business logic
- `crud.py` — Database operations (inherits from `base_crud.py`)
- `model.py` — SQLAlchemy ORM models (inherits from `ModelMixin`)
- `schema.py` — Pydantic request/response schemas
- `param.py` — Query parameter models

**Key Conventions**:
- All models use `ModelMixin` (provides `id`, `created_at`, `updated_at`, `created_id`, `tenant_id`)
- Async throughout (async SQLAlchemy sessions, async route handlers)
- Unified response format via `app/common/response.py`
- Date/time serialization: use `model_dump(mode='json')` for JSON output, `model_dump(mode='python')` for ORM
- Environment loaded via `ENVIRONMENT` env var (dev/prod), config in `env/.env.{env}`
- First startup auto-creates tables and seeds initial data

### Frontend Web Structure

```
frontend/web/
├── src/
│   ├── api/          # API client functions (auto-generated)
│   ├── views/        # Page components (mirrors backend modules)
│   ├── components/   # Reusable UI components
│   ├── store/        # Pinia stores
│   ├── router/       # Vue Router config
│   ├── utils/        # Helpers (request, auth, etc.)
│   └── assets/       # Static assets
├── .env.development  # Dev API endpoint
└── vite.config.ts    # Vite config with auto-imports
```

## Development Workflow

1. **Backend changes**:
   - Modify models in `app/api/v1/module_*/model.py`
   - Generate migration: `uv run main.py revision --env=dev`
   - Apply migration: `uv run main.py upgrade --env=dev`
   - Test with `pytest tests/`

2. **Adding a new module**:
   - Create `app/api/v1/module_{name}/` with controller/service/crud/model/schema
   - Register routes in `app/scripts/init_app.py` (auto-discovered)
   - Follow existing module patterns (see `module_system/user/` as reference)

3. **Frontend changes**:
   - Update API client in `src/api/`
   - Add views in `src/views/`
   - Routes auto-generated from backend menu data

## Configuration

- Backend config: `backend/env/.env.{dev|prod}` (copy from `.example` files)
- Frontend config: `frontend/web/.env.{development|production}`
- Database URL, Redis URL, server port all in backend `.env`
- Default dev port: 8001 (backend), 5173 (frontend)

## Code Style

**Backend**:
- Ruff for linting/formatting (config in `pyproject.toml`)
- Line length: 100
- Double quotes, 4-space indent
- Type hints encouraged but not enforced

**Frontend**:
- ESLint + Prettier + Stylelint (configs in root)
- TypeScript strict mode
- Vue 3 Composition API (`<script setup>`)
- Element Plus components (auto-imported)
