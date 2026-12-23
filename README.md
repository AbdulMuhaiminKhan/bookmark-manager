<p align="center">
  <img src="docs/banner.svg" alt="Bookmark Manager: Django, PostgreSQL, Redis, Nginx, Docker, Kubernetes" width="100%">
</p>

<p align="center">
  <a href="https://github.com/AbdulMuhaiminKhan/bookmark-manager/actions/workflows/ci-cd.yml"><img alt="CI/CD" src="https://github.com/AbdulMuhaiminKhan/bookmark-manager/actions/workflows/ci-cd.yml/badge.svg"></a>
  <img alt="Django" src="https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white">
  <img alt="Redis" src="https://img.shields.io/badge/Redis-DC382D?style=flat-square&logo=redis&logoColor=white">
  <img alt="Nginx" src="https://img.shields.io/badge/Nginx-009639?style=flat-square&logo=nginx&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white">
  <img alt="Kubernetes" src="https://img.shields.io/badge/Kubernetes-326CE5?style=flat-square&logo=kubernetes&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green?style=flat-square">
</p>

<p align="center">
  A production-style Django bookmark manager built to practise the full DevOps path:<br>
  containers, a reverse proxy, caching, CI/CD, backups and Kubernetes manifests.
</p>

<p align="center">
  <b><a href="https://abdulmuhaiminkhan.github.io/bookmark-manager/">Try the demo in your browser</a></b> and see which service answers each click.
</p>

## What it does

- Save, edit and delete bookmarks
- Mark favorites, and filter by them
- Search titles and addresses
- Cache the full list in Redis for 60 seconds, and clear it on every change

There are no user accounts: everyone who can open the site shares one list. The admin panel does need a login.

## How a request travels

```
browser -> nginx :80 -> Gunicorn (3 workers) -> Django -> Redis       cached list
                                                       -> PostgreSQL  bookmarks
```

nginx serves the static files itself and passes everything else to Django.

## Quick start

You need Docker with Compose v2.

```bash
git clone https://github.com/AbdulMuhaiminKhan/bookmark-manager.git
cd bookmark-manager
cp .env.example .env
docker compose up -d --build
```

Open http://localhost. Migrations and static files are handled at startup. For the admin panel at `/admin/`, create a user first:

```bash
docker compose exec web sh -c "PYTHONPATH=/app python bookmarks/django_manage.py createsuperuser"
```

## Settings

Set in `.env`, which is never committed.

| Variable | Purpose |
|---|---|
| `DEBUG` | `1` for development, `0` otherwise |
| `SECRET_KEY` | Required when `DEBUG=0`. The app refuses to start without it. |
| `ALLOWED_HOSTS` | Extra host names, comma separated. `localhost` always works. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | PostgreSQL |

## Pages

| Path | Purpose |
|---|---|
| `/`, `/?q=…`, `/?favorites=1` | List, search, favorites |
| `/add/`, `/<id>/edit/`, `/<id>/delete/`, `/<id>/favorite/` | Change bookmarks |
| `/health/` | Checks the database, the cache and the bookmark table |
| `/ready/`, `/live/` | Kubernetes probes |
| `/admin/` | Django admin |

## Tests

Nine tests run against real PostgreSQL and Redis. With the stack running:

```bash
docker compose exec web sh -c "PYTHONPATH=/app python bookmarks/django_manage.py test bookmarks"
```

## CI/CD

[`ci-cd.yml`](.github/workflows/ci-cd.yml) runs on every pull request and every push to `master`:

1. **test**: lint, a check for missing migrations, and the tests with PostgreSQL and Redis
2. **stack**: starts the whole Compose stack and asks nginx for the page, the stylesheet and `/health/`
3. **images**: builds the production images. A `v*` tag also publishes them to GitHub Container Registry.

Nothing is deployed automatically.

## Kubernetes

[`k8s/deployment.yaml`](k8s/deployment.yaml) has PostgreSQL, Redis, three to ten Django pods and two nginx pods. Build and push the images, set your own secrets, then:

```bash
kubectl apply -f k8s/deployment.yaml
```

See [k8s/README.md](k8s/README.md).

## Backups

```bash
./backup.sh                                       # database and media, keeps 7 days
./restore.sh backups/db_20260418_143000.sql.gz    # asks before overwriting
```

## Before using it on the internet

This is a practice project. It would still need HTTPS, user accounts and a stronger database password than the one in `.env.example`.

## License

MIT, see [LICENSE](LICENSE).

---

<p align="center">Built by <a href="https://github.com/AbdulMuhaiminKhan">Abdul Muhaimin Khan</a></p>
