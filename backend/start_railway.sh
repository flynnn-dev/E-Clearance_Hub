#!/usr/bin/env bash
set -eu
python manage.py migrate
python manage.py seed_demo_accounts
python manage.py load_sample_students
exec waitress-serve --host=0.0.0.0 --port="${PORT:-8080}" config.wsgi:application
