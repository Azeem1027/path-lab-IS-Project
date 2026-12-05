"""
Database Reset & Recreation Script
- Drops all tables from PostgreSQL using SQLAlchemy metadata.
- Re-creates all tables from models.py.
- Seeds fresh clean records with Argon2id hashed passwords and AES-256-GCM envelope encryption.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from database import engine, Base
import models
from seed import seed_database


def reset_and_recreate_db():
    print("1. Connecting to PostgreSQL and dropping all existing tables...")
    Base.metadata.drop_all(bind=engine)
    print("   ✓ Existing tables dropped.")

    print("2. Creating all new tables from current SQLAlchemy models...")
    Base.metadata.create_all(bind=engine)
    print("   ✓ Tables created successfully:")
    for table_name in Base.metadata.tables.keys():
        print(f"     - {table_name}")

    print("3. Seeding fresh database with Argon2id hashing and AES-256-GCM envelope encryption...")
    seed_database()
    print("\n🎉 Complete: All tables recreated and initialized!")


if __name__ == "__main__":
    reset_and_recreate_db()
