"""Reproducible local SQA environment; no production credentials are required."""
import os
from pathlib import Path
_backend = Path(__file__).resolve().parent.parent
# This dedicated profile always targets its local fixture, regardless of unrelated shell variables.
os.environ["DEBUG"] = os.environ.get("SQA_DEBUG", "True")
for _key,_value in {"DB_ENGINE":"django.db.backends.sqlite3","DB_NAME":os.environ.get("SQA_LOCAL_DB",str(_backend/"db.sqlite3")),"DB_USER":"","DB_PASSWORD":"","DB_HOST":"","DB_PORT":""}.items():
    os.environ[_key]=_value
for _key, _value in {
    "DB_ENGINE":"django.db.backends.sqlite3", "DB_NAME":str(_backend/"db.sqlite3"),
    "DB_USER":"", "DB_PASSWORD":"", "DB_HOST":"", "DB_PORT":"",
    "EMAIL_BACKEND":"django.core.mail.backends.locmem.EmailBackend", "EMAIL_HOST":"localhost",
    "EMAIL_PORT":"25", "EMAIL_USE_TLS":"False", "EMAIL_HOST_USER":"", "EMAIL_HOST_PASSWORD":"",
    "STRIPE_SECRET_KEY":"", "STRIPE_WEBHOOK_SECRET":"", "STRIPE_PUBLISHABLE_KEY":"",
    "FRONT_END_URL":"http://localhost:3000", "ADMIN_URL":"http://localhost:5173",
    "AYD_CHATBOT_ID":"", "AYD_WIDGET_ID":"", "AYD_API_KEY":"", "USE_AI":"False", "USE_ASGI":"False",
}.items():
    os.environ.setdefault(_key,_value)
from .settings import *
EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
