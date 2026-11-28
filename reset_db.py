"""
Database Reset & Recreation Script
- Drops all tables and sequences in PostgreSQL (via DROP SCHEMA public CASCADE).
- Re-creates the public schema.
- Re-creates all tables from models.py.
- Seeds fresh clean records with plain text baseline values.
"""
import sys
import os
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(__file__))

from database import engine, Base
import models
from seed import seed_database

def reset_and_recreate_db():
    print("1. Connecting to PostgreSQL and dropping all existing tables...")
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE;"))
        conn.execute(text("CREATE SCHEMA public;"))
        conn.execute(text("GRANT ALL ON SCHEMA public TO postgres;"))
        conn.execute(text("GRANT ALL ON SCHEMA public TO public;"))
    print("   ✓ Public schema wiped and recreated.")

    print("2. Creating all new tables from current SQLAlchemy models...")
    Base.metadata.create_all(bind=engine)
    print("   ✓ Tables created successfully:")
    for table_name in Base.metadata.tables.keys():
        print(f"     - {table_name}")

    print("3. Seeding fresh database with unencrypted, plain text baseline data...")
    seed_database()
    print("\n🎉 Complete: All tables recreated and initialized with clean plain text values!")

if __name__ == "__main__":
    reset_and_recreate_db()
