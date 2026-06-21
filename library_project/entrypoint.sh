#!/bin/sh
set -e

echo "Waiting for PostgreSQL at ${POSTGRES_HOST:-db}:${POSTGRES_PORT:-5432}..."
while ! nc -z "${POSTGRES_HOST:-db}" "${POSTGRES_PORT:-5432}"; do
  sleep 0.5
done
echo "PostgreSQL is up."

echo "Waiting for Redis at ${REDIS_HOST_CHECK:-redis}:6379..."
while ! nc -z redis 6379; do
  sleep 0.5
done
echo "Redis is up."

if [ "$1" = "python" ] && [ "$2" = "manage.py" ] && [ "$3" = "runserver" ]; then
  echo "Running migrations..."
  python manage.py migrate --noinput

  echo "Collecting static files..."
  python manage.py collectstatic --noinput

  echo "Creating default superuser if it doesn't exist (admin/admin12345)..."
  python manage.py shell -c "
from django.contrib.auth.models import User
from accounts.models import Member
if not User.objects.filter(username='admin').exists():
    u = User.objects.create_superuser('admin', 'admin@example.com', 'admin12345')
    Member.objects.get_or_create(user=u)
    print('Superuser created.')
else:
    print('Superuser already exists.')
"
fi

echo "Starting service: $@"
exec "$@"
