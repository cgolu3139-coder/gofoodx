#!/usr/bin/env bash
# Render build script: runs on every deploy.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

# Free Render plans have no Shell, so the admin account and sample menu are
# created here from environment variables instead.
# Creates the admin only if DJANGO_SUPERUSER_USERNAME/EMAIL/PASSWORD are set;
# if the user already exists, this step is skipped safely.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --no-input || echo "Superuser already exists, skipping."
fi

# Loads the sample dishes only when SEED_MENU=true (safe to leave on; it never duplicates).
if [ "$SEED_MENU" = "true" ]; then
  python manage.py seed_menu
fi
