import os as _os
import sys as _sys
_APP_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'courseinsights')
if _APP_DIR not in _sys.path:
    _sys.path.insert(0, _APP_DIR)

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCRIPT = r'''
import re, app
c = app.app.test_client()
r = c.get('/', base_url='http://127.0.0.1:8765')
assert r.status_code == 200 and 'uploadForm' in r.text, r.status_code
assert 'Sign Out' not in r.text
assert c.get('/login', base_url='http://127.0.0.1:8765').status_code == 302
bad = c.get('/', base_url='http://attacker.example')
assert bad.status_code == 400, bad.status_code
print('ok')
'''


def run(env_extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ('APP_ENV', 'FLY_APP_NAME', 'FLY_MACHINE_ID', 'RAILWAY_ENVIRONMENT',
                        'APP_PASSWORD', 'AUTHORIZED_OPERATORS', 'LOCAL_MODE')}
    env.update(env_extra)
    return subprocess.run([sys.executable, '-c', SCRIPT], cwd=os.path.join(ROOT, 'courseinsights'), env=env,
                          capture_output=True, text=True, timeout=120)


class LocalModeTests(unittest.TestCase):
    def test_local_mode_skips_sign_in_and_rejects_foreign_hosts(self):
        result = run({'LOCAL_MODE': '1'})
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertIn('ok', result.stdout)

    def test_local_mode_is_refused_in_production(self):
        result = run({'LOCAL_MODE': '1', 'APP_ENV': 'production',
                      'APP_PASSWORD': 'x', 'AUTHORIZED_OPERATORS': 'a', 'SECRET_KEY': 'k' * 40})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('LOCAL_MODE cannot be used in production', result.stderr)

    def test_sign_in_still_required_without_local_mode(self):
        result = run({'APP_PASSWORD': 'x'})
        self.assertNotEqual(result.returncode, 0)  # the script's sign-in assertions fail


if __name__ == '__main__':
    unittest.main()
