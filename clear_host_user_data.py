#!/usr/bin/env python3
"""
Script to delete all host and user related data
This script will:
1. Delete all bookings
2. Delete all vehicles
3. Delete all hosts
4. Delete all users
5. Keep only the admin data
"""

import sqlite3
import os

def clear_host_user_data():
    """Delete all host and user related data"""
    
    # Connect to database
    conn = sqlite3.connect('car_rental.db')
    cursor = conn.cursor()
    
    try:
        # Get counts before deletion
        cursor.execute("SELECT COUNT(*) FROM bookings")
        bookings_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM vehicles")
        vehicles_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM hosts")
        hosts_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users")
        users_count = cursor.fetchone()[0]
        
        print(f"Found {bookings_count} bookings, {vehicles_count} vehicles, {hosts_count} hosts, {users_count} users")
        
        # Delete all bookings (related to users)
        cursor.execute("DELETE FROM bookings")
        print("All bookings deleted")
        
        # Delete all vehicles (related to hosts)
        cursor.execute("DELETE FROM vehicles")
        print("All vehicles deleted")
        
        # Delete all hosts
        cursor.execute("DELETE FROM hosts")
        print("All hosts deleted")
        
        # Delete all users
        cursor.execute("DELETE FROM users")
        print("All users deleted")
        
        # Reset auto-increment counters for these tables
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('bookings', 'vehicles', 'hosts', 'users')")
        print("Auto-increment counters reset")
        
        # Commit changes
        conn.commit()
        
        # Verify deletion
        cursor.execute("SELECT 'bookings' as table_name, COUNT(*) as count FROM bookings UNION ALL SELECT 'vehicles', COUNT(*) FROM vehicles UNION ALL SELECT 'hosts', COUNT(*) FROM hosts UNION ALL SELECT 'users', COUNT(*) FROM users")
        results = cursor.fetchall()
        
        for table_name, count in results:
            print(f"{table_name}: {count} records remaining")
        
    except Exception as e:
        print(f"Error occurred: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    clear_host_user_data()
    print("All host and user related data has been cleared successfully")
