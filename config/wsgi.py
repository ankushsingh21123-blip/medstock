import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DB_PATH", "/tmp/medstock.sqlite3")

from django.core.management import call_command  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
try:
    call_command("migrate", run_syncdb=True, verbosity=0, interactive=False)
except Exception:  # pragma: no cover - best effort on cold start
    pass
