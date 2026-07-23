from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Attempt to connect to PostgreSQL. If connection fails, fallback to local SQLite database.
db_url = settings.DATABASE_URL
if db_url.startswith("postgresql"):
    try:
        # Check connection quickly with a 2 second timeout
        temp_engine = create_engine(db_url, connect_args={"connect_timeout": 2})
        with temp_engine.connect() as conn:
            pass
        engine = create_engine(db_url, pool_pre_ping=True)
        print("Database Connection Status: Connected to PostgreSQL server successfully.")
    except Exception:
        print("Database Connection Status: PostgreSQL is unreachable on localhost. Falling back to local SQLite file: sqlite:///indoor_nav.db")
        db_url = "sqlite:///indoor_nav.db"
        engine = create_engine(db_url, connect_args={"check_same_thread": False})
else:
    engine = create_engine(db_url, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """
    Dependency injection helper to yield database sessions.
    Automatically closes session after processing requests.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
