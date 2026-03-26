import sqlite3

def migrate():
    conn = sqlite3.connect('event_management.db')
    cursor = conn.cursor()
    try:
        cursor.execute('ALTER TABLE events ADD COLUMN creator_id INTEGER REFERENCES users(id)')
        conn.commit()
        print("Migration successful: Added creator_id to events table.")
    except sqlite3.OperationalError as e:
        print(f"Migration error (column might already exist): {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
