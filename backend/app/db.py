import os
from urllib.parse import quote_plus, urlparse
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from .env import load_project_env

load_project_env()

_RAW_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("MYSQL_PUBLIC_URL")
    or os.getenv("MYSQL_URL")
    or ""
).strip()

if _RAW_URL:
    _parsed = urlparse(_RAW_URL)
    DB_USER = _parsed.username or os.getenv("DB_USER") or os.getenv("MYSQLUSER") or "root"
    DB_PASSWORD = _parsed.password if _parsed.password is not None else (os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD") or "")
    DB_HOST = _parsed.hostname or os.getenv("DB_HOST") or os.getenv("MYSQLHOST") or "localhost"
    DB_PORT = str(_parsed.port or os.getenv("DB_PORT") or os.getenv("MYSQLPORT") or "3306")
    DB_NAME = _parsed.path.lstrip("/") or os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE") or "smarthire"
else:
    DB_USER = os.getenv("DB_USER") or os.getenv("MYSQLUSER") or "root"
    DB_PASSWORD = os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD") or ""
    DB_HOST = os.getenv("DB_HOST") or os.getenv("MYSQLHOST") or "localhost"
    DB_PORT = os.getenv("DB_PORT") or os.getenv("MYSQLPORT") or "3306"
    DB_NAME = os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE") or "smarthire"

SQLALCHEMY_DATABASE_URL = (
    f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
