"""
PythonAnywhere WSGI Entry Point for Electronic Voting Machine (EVM).

In the PythonAnywhere Web tab WSGI configuration file, point to this module:

    import os
    import sys

    project_home = '/home/YOUR_USERNAME/EVM/server'
    if project_home not in sys.path:
        sys.path.insert(0, project_home)

    from wsgi import application  # noqa: E402, F401
"""

import os
import sys

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

os.environ.setdefault("APP_ENV", "production")

from dotenv import load_dotenv

load_dotenv(os.path.join(SERVER_DIR, ".env"))

import config  # noqa: E402

config.validate_production_config()

from app import app as application  # noqa: E402, F401
