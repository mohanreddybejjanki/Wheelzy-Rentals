import sqlite3

def migrate():
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()

    # Check if 'picked_up' column exists
    cursor.execute("PRAGMA table_info(bookings)")
    columns = [info[1] for info in cursor.fetchall()]
    if 'picked_up' not in columns:
        cursor.execute("ALTER TABLE bookings ADD COLUMN picked_up INTEGER DEFAULT 0")
        print("Column 'picked_up' added to bookings table.")
    else:
        print("Column 'picked_up' already exists in bookings table.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
