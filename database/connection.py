import os
from pathlib import Path
from urllib.parse import quote_plus, urlparse, parse_qs
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

def _load_root_env() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=env_path, override=False)
    except ImportError:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)

_load_root_env()

_RAW_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("MYSQL_PUBLIC_URL")
    or os.getenv("MYSQL_URL")
    or ""
).strip()

_URL_SSL_REQUIRED = False

if _RAW_URL:
    _parsed = urlparse(_RAW_URL)
    _query = parse_qs(_parsed.query)
    _ssl_mode = (_query.get("ssl-mode") or _query.get("ssl_mode") or [""])[0].lower()
    _URL_SSL_REQUIRED = _ssl_mode in ("required", "verify_ca", "verify_identity", "true", "1")
    DB_USER = _parsed.username or os.getenv("DB_USER") or os.getenv("MYSQLUSER") or "root"
    DB_PASSWORD = _parsed.password if _parsed.password is not None else (os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD") or "")
    DB_HOST = _parsed.hostname or os.getenv("DB_HOST") or os.getenv("MYSQLHOST") or "localhost"
    DB_PORT = str(_parsed.port or os.getenv("DB_PORT") or os.getenv("MYSQLPORT") or "3306")
    DB_NAME = _parsed.path.lstrip("/") or os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE") or "smarthire"
else:
    # Database connection configuration (MySQL 3306)
    DB_USER = os.getenv("DB_USER") or os.getenv("MYSQLUSER") or "root"
    DB_PASSWORD = os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD") or ""
    DB_HOST = os.getenv("DB_HOST") or os.getenv("MYSQLHOST") or "localhost"
    DB_PORT = os.getenv("DB_PORT") or os.getenv("MYSQLPORT") or "3306"
    DB_NAME = os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE") or "smarthire"

_DB_SSL_ENV = os.getenv("DB_SSL", "").strip().lower()
_IS_REMOTE_HOST = DB_HOST not in ("localhost", "127.0.0.1", "::1")
_USE_SSL = (
    _DB_SSL_ENV in ("1", "true", "yes", "required")
    or _URL_SSL_REQUIRED
    or (_IS_REMOTE_HOST and _DB_SSL_ENV not in ("0", "false", "no", "disabled"))
)
_DB_SSL_CA = os.getenv("DB_SSL_CA", "").strip()
DB_SSL_CONFIG = ({"ca": _DB_SSL_CA} if _DB_SSL_CA else {"check_hostname": False}) if _USE_SSL else None

SQLALCHEMY_DATABASE_URL = (
    f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

_CONNECT_ARGS = {"ssl": DB_SSL_CONFIG} if DB_SSL_CONFIG else {}

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=_CONNECT_ARGS,
    pool_pre_ping=True,
    pool_recycle=3600
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency for yielding a transactional database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
