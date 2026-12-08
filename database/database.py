"""Database initialization helpers for scripts and local administration."""
from app import create_app
from app.extensions import db

def initialize_database():
    app=create_app()
    with app.app_context():
        db.create_all()
        return db.engine.url.database

if __name__ == "__main__": print(initialize_database())
