import sqlite3

def migrate():
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()

    # Check if 'transmission_type' column exists
    cursor.execute("PRAGMA table_info(vehicles)")
    columns = [info[1] for info in cursor.fetchall()]
    if 'transmission_type' not in columns:
        cursor.execute("ALTER TABLE vehicles ADD COLUMN transmission_type TEXT")
        print("Column 'transmission_type' added to vehicles table.")
    else:
        print("Column 'transmission_type' already exists in vehicles table.")

    # Check if 'fuel_type' column exists
    if 'fuel_type' not in columns:
        cursor.execute("ALTER TABLE vehicles ADD COLUMN fuel_type TEXT")
        print("Column 'fuel_type' added to vehicles table.")
    else:
        print("Column 'fuel_type' already exists in vehicles table.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
