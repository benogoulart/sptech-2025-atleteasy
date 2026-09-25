import os
from datetime import timedelta


def _env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def _env_int(name, default):
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f'{name} deve ser um número inteiro') from exc


class Config:
    APP_ENV = os.getenv('APP_ENV', 'development').lower()
    SECRET_KEY = os.getenv('SECRET_KEY') or 'atleteasy-local-development'
    DEBUG = _env_bool('FLASK_DEBUG', False)
    TESTING = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = _env_bool('SESSION_COOKIE_SECURE', APP_ENV == 'production')
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    MAX_CONTENT_LENGTH = _env_int('MAX_CONTENT_LENGTH', 2 * 1024 * 1024)


db_config = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'AtletEasy'),
    'port': _env_int('DB_PORT', 3306),
    'user': os.getenv('DB_USER', ''),
    'password': os.getenv('DB_PASSWORD', ''),
    'connection_timeout': _env_int('DB_CONNECTION_TIMEOUT', 5),
    'use_unicode': True,
    'autocommit': False,
}
