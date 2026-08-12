import os
import time
import subprocess
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

def wait_for_db(db_url, timeout=60):
    """Wait until the database is accepting connections."""
    engine = create_engine(db_url)
    start_time = time.time()
    
    print(f"Waiting for database to become available...")
    while time.time() - start_time < timeout:
        try:
            with engine.connect() as conn:
                print("Database is ready!")
                return True
        except OperationalError:
            time.sleep(2)
            
    print("Timeout waiting for database.")
    return False

def init_db():
    db_url = os.environ.get('DATABASE_URL')
    if not db_url:
        print("DATABASE_URL not set. Skipping Docker DB initialization.")
        return

    # Wait for MySQL to boot up
    if not wait_for_db(db_url):
        return

    try:
        # Run Alembic migrations
        print("Running database migrations...")
        subprocess.run(["flask", "db", "upgrade"], check=True)
        print("Database migrations applied successfully.")
        
        # Run seeding script
        print("Running data seeding script...")
        subprocess.run(["python", "scripts_and_tests/seed_db.py"], check=True)
        print("Database seeding completed.")
        
    except subprocess.CalledProcessError as e:
        print(f"Error executing database initialization command: {e}")
        
if __name__ == "__main__":
    init_db()
