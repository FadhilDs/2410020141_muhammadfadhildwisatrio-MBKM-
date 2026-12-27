import sqlite3
from pathlib import Path
import click
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(e=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = get_db()
    conn.executescript((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
    conn.commit()

def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        """Membuat tabel basis data."""
        init_db()
        click.echo("Basis data siap.")
