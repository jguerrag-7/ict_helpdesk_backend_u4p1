#!/bin/sh
set -e

if [ -z "$DJANGO_SECRET_KEY" ] && [ ! -s "$DJANGO_SECRET_KEY_FILE" ]; then
    umask 077
    python -c "import secrets; print(secrets.token_urlsafe(64))" > "$DJANGO_SECRET_KEY_FILE"
fi

# Guarda las migraciones de todas las apps en un solo volumen para conservarlas al recrear el contenedor.
for dir in apps/*/migrations; do
    [ -L "$dir" ] && continue
    store="$MIGRATIONS_DIR/$(basename "$(dirname "$dir")")"
    mkdir -p "$store"
    cp "$dir"/*.py "$store"/
    rm -rf "$dir"
    ln -s "$store" "$dir"
done

python manage.py makemigrations --noinput
python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput --verbosity 0
python manage.py seed_initial_data

exec "$@"
