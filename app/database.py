from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = "sqlite:///./finora.db"

# Configure SQLite for concurrent access
engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "timeout": 30,  # Wait 30 seconds for database lock
    },
    # Use StaticPool for production, NullPool for concurrent requests
    poolclass=StaticPool,
    pool_pre_ping=True,  # Verify connections before using
    echo=False,  # Set to True for SQL logging
)

# Enable WAL mode for better concurrent access
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    # WAL mode allows reads during writes
    cursor.execute("PRAGMA journal_mode=WAL")
    # Increase cache size for better performance
    cursor.execute("PRAGMA cache_size=10000")
    # Synchronous mode balances safety and performance
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=True,  # Use autoflush for better transaction management
    bind=engine,
    expire_on_commit=True,  # Prevent detached object errors
)

Base = declarative_base()

# Session management with proper error handling
def get_db():
    """
    Dependency for database sessions with proper cleanup.
    Handles concurrent requests safely.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database error: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()
