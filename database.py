import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

# Simple .env loader (force-overwrites existing env vars)
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+psycopg://postgres:12345678@127.0.0.1:5432/pathology_db"
)

# SQLAlchemy engine and session factory (pool_pre_ping prevents closed SSL connection errors)
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declarative base model
Base = declarative_base()

# Initialize tables and migration helper
def init_db():
    Base.metadata.create_all(bind=engine)
    try:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS username VARCHAR;"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS password VARCHAR;"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS email TEXT;"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS email_hash VARCHAR(64);"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS medical_history TEXT;"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS cnic_hash VARCHAR(64);"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS totp_secret TEXT;"))
            conn.execute(text("ALTER TABLE patients ADD COLUMN IF NOT EXISTS totp_enabled BOOLEAN DEFAULT FALSE;"))
            conn.execute(text("ALTER TABLE doctors ADD COLUMN IF NOT EXISTS email VARCHAR;"))
            conn.execute(text("ALTER TABLE doctors ADD COLUMN IF NOT EXISTS totp_secret TEXT;"))
            conn.execute(text("ALTER TABLE doctors ADD COLUMN IF NOT EXISTS totp_enabled BOOLEAN DEFAULT FALSE;"))
            conn.execute(text("ALTER TABLE login_challenges ADD COLUMN IF NOT EXISTS auth_method VARCHAR(20) DEFAULT 'email';"))
            conn.execute(text("ALTER TABLE login_challenges ALTER COLUMN otp_code DROP NOT NULL;"))
    except Exception:
        pass

# Dependency to get DB session per request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
