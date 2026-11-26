import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['DJANGO_SETTINGS_MODULE'] = 'support_desk.e2e_settings'
os.environ['DJANGO_DEBUG'] = '1'

import django
django.setup()

from django.conf import settings
from django.core.management import call_command

database = Path(settings.DATABASES['default']['NAME'])
database.parent.mkdir(parents=True, exist_ok=True)
database.unlink(missing_ok=True)
call_command('migrate', interactive=False)
call_command('seed_demo')
call_command('runserver', '127.0.0.1:8000', use_reloader=False)
