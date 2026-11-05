
import sqlite3
from pathlib import Path

# Find the main KAUTILYA project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Set the database file location
DB_PATH = BASE_DIR / "autopay_manager.db"


def get_connection():
    """Create and return a database connection."""

    connection = sqlite3.connect(DB_PATH)

    # Enable foreign key relationships
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
