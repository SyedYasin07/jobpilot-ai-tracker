# JobPilot AI Tracker

A full-stack job application tracker built with **FastAPI**, **SQLModel**, **PostgreSQL**, **React**, **TypeScript**, and **Tailwind CSS**. Track job applications across a drag-and-drop Kanban board and searchable table, manage companies, tags, resumes, and follow-up reminders.

Built on top of Sebastián Ramírez's [Full Stack FastAPI Template](https://github.com/fastapi/full-stack-fastapi-template) (MIT License).

---

## Features

- **Kanban Board & Table Views:** Drag-and-drop application status updates (`wishlist`, `applied`, `interview`, `offer`, `rejected`) using `@dnd-kit`, alongside a sortable/filterable table and detail drawer.
- **Company & Tag Management:** Auto-create or link companies and color-coded tags per application.
- **Resume & Version Tracking:** Manage resumes and resume versions linked to applications.
- **Reminders & Status History:** Schedule follow-up and deadline reminders and audit status transitions.
- **Authentication & Role Support:** JWT authentication, password recovery, and user/admin management.

---

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, SQLModel, Alembic, PostgreSQL, Pytest, `uv`
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, shadcn/ui, TanStack Router, TanStack Query, TanStack Table, `@dnd-kit`
- **Testing & CI:** Pytest (with SQLite in-memory test harness), Playwright, Biome, GitHub Actions

---

## Setup Steps

### 1. Clone the repository
```bash
git clone https://github.com/SyedYasin07/jobpilot-ai-tracker.git
cd jobpilot-ai-tracker
```

### 2. Backend (Local with `uv`)
```bash
cd backend
uv sync
TEST_DATABASE_URL=sqlite:///:memory: uv run pytest -v
```
For full Docker Compose development (PostgreSQL + Mailpit + backend + frontend), see [development.md](./development.md) and [deployment-docker-compose.md](./deployment-docker-compose.md).

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
To verify the production TypeScript & Vite build:
```bash
npm run build
```

---

## Screenshots

| Login | Dashboard |
| --- | --- |
| ![Login](img/login.png) | ![Dashboard](img/dashboard.png) |

| Dark Mode | Interactive API Docs |
| --- | --- |
| ![Dark Mode](img/dashboard-dark.png) | ![API Docs](img/docs.png) |

---

## Future Improvements

- AI-assisted resume-to-job-description matching and keyword gap analysis
- Automated email/calendar reminder notifications
- CSV/JSON export of application history and analytics

---

## License

Licensed under the MIT License — see [LICENSE](./LICENSE) (original template copyright © 2019 Sebastián Ramírez).
