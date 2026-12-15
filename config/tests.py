import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

class ProductionSettingsTest(SimpleTestCase):
    def test_refuses_to_start_without_secret_key_when_debug_off(self):
        env = os.environ.copy()
        env.pop("DJANGO_SECRET_KEY", None)
        env["DJANGO_DEBUG"] = "0"
        result = subprocess.run(
            [sys.executable, "-c", "import django; django.setup()"],
             cwd=settings.BASE_DIR,
             env=env,
             capture_output=True,
                text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Set DJANGO_SECRET_KEY", result.stderr)