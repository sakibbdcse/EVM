"""
PythonAnywhere WSGI Configuration File Template
==============================================
Copy the contents below into your PythonAnywhere Web tab WSGI configuration file
(e.g. /var/www/yourusername_pythonanywhere_com_wsgi.py) and replace `YOUR_USERNAME`
with your PythonAnywhere username.

In the PythonAnywhere Web tab:
  - Python version: Python 3.13
  - Virtualenv:     /home/YOUR_USERNAME/.virtualenvs/evm-env
  - Source code:    /home/YOUR_USERNAME/EVM/server
"""

import os
import sys

# Absolute path to the `server` directory containing wsgi.py, app.py, and .env
project_home = "/home/YOUR_USERNAME/EVM/server"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Ensure production environment defaults even before loading server/.env
os.environ.setdefault("APP_ENV", "production")

from wsgi import application  # noqa: E402, F401
