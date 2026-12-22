import sqlite3

DATABASE = "papershelf.db"

def get_db_connection():
    conn =sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn= get_db_connection()

    conn.execute("""
    CREATE TABLE papers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT,
        author TEXT NOT NULL,
        abstract TEXT,
        file_path TEXT
    )
   """)

    conn.commit()
    conn.close()
import sqlite3
from contextlib import closing
from pathlib import Path

DATABASE = Path(__file__).resolve().with_name("papershelf.db")


def get_db_connection(database=DATABASE):
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(database=DATABASE):
    with closing(get_db_connection(database)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                author TEXT NOT NULL,
                year INTEGER,
                abstract TEXT,
                file_path TEXT
            )
            """
        )

        columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(papers)")
        }
        if "category" not in columns:
            conn.execute("ALTER TABLE papers ADD COLUMN category TEXT")
        if "year" not in columns:
            conn.execute("ALTER TABLE papers ADD COLUMN year INTEGER")

        conn.commit()