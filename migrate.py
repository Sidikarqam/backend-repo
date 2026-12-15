"""Membuat database dan menjalankan migrasi yang belum pernah dijalankan."""
from pathlib import Path

from db import DB_NAME, connect

MIGRATIONS = Path(__file__).resolve().parent.parent / "database" / "migrations"


def migrate():
    conn = connect(database=None)
    with conn, conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4")
        conn.select_db(DB_NAME)
        cur.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(255) PRIMARY KEY)")
        cur.execute("SELECT version FROM schema_migrations")
        done = {row["version"] for row in cur.fetchall()}
        for file in sorted(MIGRATIONS.glob("*.sql")):
            if file.name in done:
                continue
            for statement in file.read_text().split(";"):
                if statement.strip():
                    cur.execute(statement)
            cur.execute("INSERT INTO schema_migrations VALUES (%s)", (file.name,))
            print("Migrasi dijalankan:", file.name)
    print("Database siap.")


if __name__ == "__main__":
    migrate()
