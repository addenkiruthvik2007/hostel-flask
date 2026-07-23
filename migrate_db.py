"""
One-time migration for the room-booking-and-verification feature.

If you already had this app running before this update, your database is
missing two new columns on the student table. This script adds them
IN PLACE — it does not delete or reset anything. All your existing admins,
students, rooms, complaints, fees, and notices are kept exactly as they are.

Run this ONCE, before starting the app again:

    python migrate_db.py

Then run the app as usual:

    python app.py

If you're setting this project up fresh (no existing database), you don't
need this script at all — just run app.py and it'll create the database
with the right structure automatically.
"""
from sqlalchemy import text
from app import create_app
from extensions import db

app = create_app()

with app.app_context():
    with db.engine.connect() as conn:
        existing_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(student)")).fetchall()]

        if not existing_cols:
            print("No 'student' table found yet — nothing to migrate. Just run: python app.py")
        else:
            changed = False

            if "requested_room_id" not in existing_cols:
                conn.execute(text("ALTER TABLE student ADD COLUMN requested_room_id INTEGER REFERENCES room(id)"))
                print("Added column: requested_room_id")
                changed = True
            else:
                print("Column requested_room_id already present — skipping.")

            if "verification_status" not in existing_cols:
                conn.execute(text("ALTER TABLE student ADD COLUMN verification_status VARCHAR(20) DEFAULT 'unverified'"))
                print("Added column: verification_status")
                conn.execute(text("UPDATE student SET verification_status = 'verified' WHERE room_id IS NOT NULL"))
                conn.execute(text("UPDATE student SET verification_status = 'unverified' WHERE room_id IS NULL"))
                print("Marked existing students with a room as 'verified', others as 'unverified'.")
                changed = True
            else:
                print("Column verification_status already present — skipping.")

            conn.commit()

            if changed:
                print("\nMigration complete. Your existing data is untouched. Run: python app.py")
            else:
                print("\nDatabase was already up to date. Run: python app.py")