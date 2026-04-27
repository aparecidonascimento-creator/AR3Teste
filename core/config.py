import os
import json
import urllib.parse
from pathlib import Path
from dotenv import load_dotenv

# Carregar variáveis de ambiente
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)

class Config:
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME")
    DB_USER = os.getenv("DB_USER")
    DB_PASS = os.getenv("DB_PASS")
    
    ZHEUS_BASE_URL = os.getenv("ZHEUS_BASE_URL", "https://api.acesso.hmra.com.br/").rstrip("/")
    HEMERA_REPORTS_BASE_URL = os.getenv("HEMERA_REPORTS_BASE_URL", "https://api.hmra.com.br/v1/hub-informacao").rstrip("/")
    
    # Carregar lista de fundos do JSON no .env
    FUNDOS_ZHEUS = json.loads(os.getenv("FUNDOS_ZHEUS", "[]"))

    @staticmethod
    def get_db_url():
        password = urllib.parse.quote_plus(Config.DB_PASS)
        return f"postgresql+psycopg2://{Config.DB_USER}:{password}@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}"
