import sqlite3

def check_vehicle_images():
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, vehicle_name, vehicle_images FROM vehicles')
    rows = cursor.fetchall()
    for row in rows:
        print(f"ID: {row[0]}, Vehicle Name: {row[1]}, Vehicle Images: {row[2]}")
    conn.close()

if __name__ == '__main__':
    check_vehicle_images()
