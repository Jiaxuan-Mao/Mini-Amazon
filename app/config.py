import os
from urllib.parse import quote_plus


class Config(object):
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # PostgreSQL configuration
    DB_NAME = os.environ.get('DB_NAME', 'amazon')
    DB_USER = os.environ.get('DB_USER', os.environ.get('USER', 'postgres'))
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    
    # Build PostgreSQL URI
    if DB_PASSWORD:
        SQLALCHEMY_DATABASE_URI = f'postgresql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    else:
        SQLALCHEMY_DATABASE_URI = f'postgresql://{quote_plus(DB_USER)}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
