import os
from pathlib import Path
from dotenv import load_dotenv


load_dotenv()


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "Data"


DB_HOST = os.getenv("PG_HOST") or os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("PG_PORT") or os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("PG_DATABASE") or os.getenv("DB_NAME", "transparencia")
DB_USER = os.getenv("PG_USER") or os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("PG_PASSWORD") or os.getenv("DB_PASSWORD", "")


DRIVE_FILE_ID = os.getenv("DRIVE_FILE_ID", "")
ZIP_FILENAME = "viagens_2025_6meses.zip"
CSV_ENCODING = "latin-1"
CSV_SEPARATOR = ";"
CHUNK_SIZE = 5000

POSTGRES_CONFIG = {
    "host": DB_HOST,
    "port": DB_PORT,
    "dbname": DB_NAME,
    "user": DB_USER,
    "password": DB_PASSWORD,
}