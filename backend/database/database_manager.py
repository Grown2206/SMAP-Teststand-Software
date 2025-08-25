from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import global_settings

# Database URL
DATABASE_URL = global_settings.DATABASE_URL

# SQLAlchemy engine
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for declarative models
Base = declarative_base()

# KORREKTUR: Fehlende Funktion zum Bereitstellen der DB-Session hinzugefügt
def get_db():
    """
    FastAPI Dependency, um eine Datenbank-Session bereitzustellen.
    Stellt sicher, dass die Session nach Gebrauch immer geschlossen wird.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialisiert die Datenbank und erstellt alle Tabellen."""
    Base.metadata.create_all(bind=engine)

