import sqlite3

def add_latitude_longitude_columns():
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()
    
    # Add latitude and longitude columns to vehicles table
    cursor.execute("ALTER TABLE vehicles ADD COLUMN latitude REAL")
    cursor.execute("ALTER TABLE vehicles ADD COLUMN longitude REAL")
    
    conn.commit()
    conn.close()
    print("Columns 'latitude' and 'longitude' added to vehicles table.")

if __name__ == "__main__":
    add_latitude_longitude_columns()
