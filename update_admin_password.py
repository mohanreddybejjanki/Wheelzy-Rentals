import sqlite3

def update_admin_password(new_password):
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE admins SET password = ? WHERE email = ?", (new_password, 'admin@example.com'))
    conn.commit()
    conn.close()
    print("Admin password updated successfully.")

if __name__ == "__main__":
    new_password = input("Enter new admin password: ")
    update_admin_password(new_password)
