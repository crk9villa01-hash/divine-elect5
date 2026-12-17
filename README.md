# DIVINE ELECT — Automotive Electrical Intelligence

Flask-powered starter for a vehicle-specific automotive electrical information platform. Includes manufacturer selection, vehicle model/year/configuration records, electrical system index, components, connector and pin data, search, and admin APIs.

## Technical accuracy
The starter database seeds manufacturer names only. It intentionally does not invent vehicle model years, engine variants, OEM connector shapes, pinouts, wire colours, voltages, fuse assignments, or factory wiring diagrams. Those require legally obtained, vehicle-specific OEM documentation and verification. Empty data areas are shown as unavailable.

## Deploy on Render
Build command: `pip install -r requirements.txt`
Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
Health check: `/healthz`
Set strong `SECRET_KEY` and `ADMIN_PASSWORD` environment variables before public use.

## Run locally
`pip install -r requirements.txt` then `python app.py`. Open http://127.0.0.1:5000.

Development login defaults to admin / ChangeMe123! only when ADMIN_PASSWORD is unset. Change it before deployment. This starter is not yet hardened for production internet use; add CSRF protection, rate limiting, MFA, backups, audit logging, and PostgreSQL before scaling.
