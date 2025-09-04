from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
import os
import sqlite3
import razorpay
import requests

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Razorpay API keys
RAZORPAY_KEY_ID = 'rzp_test_xnSS3XKgWrXuoG'
RAZORPAY_KEY_SECRET = 'GGiwBQxfUjqINjrthfSPSdil'

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

def get_db_connection():
    conn = sqlite3.connect('car_rental.db')
    conn.row_factory = sqlite3.Row
    return conn

def get_coordinates_from_address(address):
    """Get latitude and longitude from address using Nominatim API"""
    try:
        # Using OpenStreetMap Nominatim API (free, no API key required)
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'limit': 1
        }
        headers = {'User-Agent': 'VehicleRentalApp/1.0'}
        
        response = requests.get(url, params=params, headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data:
                return float(data[0]['lat']), float(data[0]['lon'])
    except Exception as e:
        print(f"Error getting coordinates for {address}: {e}")
    return None, None

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS hosts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            contact_number TEXT,
            id_proof TEXT,
            address TEXT,
            blocked INTEGER DEFAULT 0
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            contact_number TEXT,
            driving_license TEXT,
            address TEXT,
            blocked INTEGER DEFAULT 0
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    # Insert predefined admin user if not exists
    cursor.execute("SELECT * FROM admins WHERE email = ?", ('admin@example.com',))
    admin = cursor.fetchone()
    if not admin:
        cursor.execute('''
            INSERT INTO admins (email, password)
            VALUES (?, ?)
        ''', ('admin@example.com', 'adminpassword'))
    conn.commit()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            host_id INTEGER NOT NULL,
            vehicle_name TEXT NOT NULL,
            brand TEXT NOT NULL,
            model_year INTEGER NOT NULL,
            rent_per_day REAL NOT NULL,
            security_deposit REAL NOT NULL,
            minimum_rental_days INTEGER NOT NULL,
            late_return_charges REAL NOT NULL,
            location TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            owner_contact TEXT NOT NULL,
            vehicle_images TEXT,
            owner_id_proof TEXT,
            transmission_type TEXT,
            fuel_type TEXT,
            FOREIGN KEY (host_id) REFERENCES hosts(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            contact TEXT NOT NULL,
            id_proof TEXT,
            license TEXT,
            from_date TEXT NOT NULL,
            from_time TEXT,
            to_date TEXT NOT NULL,
            to_time TEXT,
            total_rent REAL NOT NULL,
            picked_up INTEGER DEFAULT 0,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        )
    ''')
    conn.commit()
    conn.close()
@app.route('/')
def home():
    return render_template('home.html')
    
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user_type = request.form.get('user_type')
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        contact_number = request.form.get('contact_number')
        address = request.form.get('address')
        file = request.files.get('file')

        if not all([username, email, password, contact_number, address, file, user_type]):
            flash('Please fill all the fields and upload the required document.')
            return redirect(url_for('register'))

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            if user_type == 'host':
                cursor.execute('INSERT INTO hosts (username, email, password, contact_number, id_proof, address, blocked) VALUES (?, ?, ?, ?, ?, ?, 0)',
                               (username, email, password, contact_number, filename, address))
            elif user_type == 'user':
                cursor.execute('INSERT INTO users (username, email, password, contact_number, driving_license, address, blocked) VALUES (?, ?, ?, ?, ?, ?, 0)',
                               (username, email, password, contact_number, filename, address))
            else:
                flash('Invalid user type.')
                return redirect(url_for('register'))

            conn.commit()
            flash('Registration successful. Please login.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already registered.')
            return redirect(url_for('register'))
        finally:
            conn.close()

    return render_template('register.html')
                
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user_type = request.form.get('user_type')

        if not all([email, password, user_type]):
            flash('Please fill all the fields.')
            return redirect(url_for('login'))

        conn = get_db_connection()
        cursor = conn.cursor()

        if user_type == 'host':
            cursor.execute('SELECT * FROM hosts WHERE email = ? AND password = ?', (email, password))
        elif user_type == 'user':
            cursor.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password))
        else:
            flash('Invalid user type.')
            return redirect(url_for('login'))

        user = cursor.fetchone()
        conn.close()

        if user:
            if user['blocked'] == 1:
                flash('Your account has been blocked. Please contact admin.', 'error')
                return redirect(url_for('login'))
            session['user_id'] = user['id']
            session['user_type'] = user_type
            session['username'] = user['username']
            session['email'] = user['email']  # Set email in session
            flash('Login successful.')
            if user_type == 'host':
                return redirect(url_for('host_profile'))
            else:
                return redirect(url_for('user_profile'))
        else:
            flash('Invalid email or password.', 'error')
            return redirect(url_for('login'))
                
    return render_template('login.html')

# Admin user email for access control
ADMIN_EMAIL = 'admin@example.com'

def is_admin():
    return session.get('is_admin', False)

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM admins WHERE email = ? AND password = ?', (email, password))
        admin = cursor.fetchone()
        conn.close()

        if admin:
            session['is_admin'] = True
            session['username'] = email
            session['user_type'] = 'admin'
            flash('Admin login successful.')
            return redirect(url_for('admin_panel'))
        else:
            flash('Invalid admin credentials.')
            return redirect(url_for('admin_login'))

    return render_template('admin_login.html')

@app.route('/admin_panel')
def admin_panel():
    if not is_admin():
        flash('Access denied.')
        return redirect(url_for('admin_login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT id, username, email, contact_number, address, blocked FROM users')
    users = cursor.fetchall()

    cursor.execute('SELECT id, username, email, contact_number, address, blocked FROM hosts')
    hosts = cursor.fetchall()

    # Filter out admin user from hosts list
    hosts = [host for host in hosts if host['email'] != ADMIN_EMAIL]

    conn.close()
    return render_template('admin_panel.html', users=users, hosts=hosts)
            
@app.route('/block_user/<int:user_id>')
def block_user(user_id):
    if not is_admin():
        flash('Access denied.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET blocked = 1 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    flash('User blocked successfully.')
    return redirect(url_for('admin_panel'))

@app.route('/unblock_user/<int:user_id>')
def unblock_user(user_id):
    if not is_admin():
        flash('Access denied.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET blocked = 0 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    flash('User unblocked successfully.')
    return redirect(url_for('admin_panel'))

@app.route('/block_host/<int:host_id>')
def block_host(host_id):
    if not is_admin():
        flash('Access denied.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE hosts SET blocked = 1 WHERE id = ?', (host_id,))
    conn.commit()
    conn.close()
    flash('Host blocked successfully.')
    return redirect(url_for('admin_panel'))

@app.route('/unblock_host/<int:host_id>')
def unblock_host(host_id):
    if not is_admin():
        flash('Access denied.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE hosts SET blocked = 0 WHERE id = ?', (host_id,))
    conn.commit()
    conn.close()
    flash('Host unblocked successfully.')
    return redirect(url_for('admin_panel'))
                
@app.route('/user_profile', methods=['GET', 'POST'])
def user_profile():
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login as user to access this page.')
        return redirect(url_for('login'))
    username = session.get('username')
    email = None
    vehicles = []
    ongoing_journeys = []
    search_location = None
    if request.method == 'POST':
        search_location = request.form.get('search_location')
    elif request.method == 'GET':
        search_location = request.args.get('search_location')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT email FROM users WHERE id = ?', (session['user_id'],))
    row = cursor.fetchone()
    if row:
        email = row['email']

    if search_location:
        cursor.execute('SELECT * FROM vehicles WHERE location LIKE ?', ('%' + search_location + '%',))
        vehicles = cursor.fetchall()

    # Query ongoing journeys where picked_up = 1
    cursor.execute('''
        SELECT b.id as booking_id, b.full_name, b.email, b.contact, b.id_proof, b.license, b.from_date, b.to_date, b.total_rent,
               v.vehicle_name, v.brand, v.model_year, v.pickup_address, v.owner_contact, v.owner_id_proof
        FROM bookings b
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE b.email = ? AND b.picked_up = 1
    ''', (email,))
    ongoing_journeys = cursor.fetchall()

    conn.close()
    return render_template('user_profile.html', username=username, email=email, vehicles=vehicles, ongoing_journeys=ongoing_journeys, search_location=search_location)
        
@app.route('/my_bookings')
def my_bookings():
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login as user to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get user's email
    cursor.execute('SELECT email FROM users WHERE id = ?', (session['user_id'],))
    user_row = cursor.fetchone()
    if not user_row:
        flash('User not found.')
        conn.close()
        return redirect(url_for('user_profile'))
    user_email = user_row['email']

    print(f"DEBUG: User email for bookings: {user_email}")

    # Query bookings joined with vehicles and hosts for this user
    cursor.execute('''
        SELECT b.id as booking_id, b.full_name, b.email, b.contact, b.id_proof as booking_id_proof, b.license, b.from_date, b.from_time, b.to_date, b.to_time, b.total_rent, b.picked_up,
               v.vehicle_name, v.brand, v.model_year, v.pickup_address, v.owner_contact, v.owner_id_proof,
               v.transmission_type, v.fuel_type,
               h.username as host_username, h.contact_number as host_contact_number, h.id_proof as host_id_proof
        FROM bookings b
        JOIN vehicles v ON b.vehicle_id = v.id
        JOIN hosts h ON v.host_id = h.id
        WHERE b.email = ?
    ''', (user_email,))
    bookings = cursor.fetchall()

    print(f"DEBUG: Number of bookings found: {len(bookings)}")

    conn.close()

    return render_template('user_bookings.html', bookings=bookings)

@app.route('/ongoing_journeys')
def ongoing_journeys():
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login as user to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get user's email
    cursor.execute('SELECT email FROM users WHERE id = ?', (session['user_id'],))
    user_row = cursor.fetchone()
    if not user_row:
        flash('User not found.')
        conn.close()
        return redirect(url_for('user_profile'))
    user_email = user_row['email']

    # Query ongoing journeys where picked_up = 1
    cursor.execute('''
        SELECT b.id as booking_id, b.full_name, b.email, b.contact, b.id_proof, b.license, 
               b.from_date, b.from_time, b.to_date, b.to_time, b.total_rent,
               v.vehicle_name, v.brand, v.model_year, v.pickup_address, v.owner_contact, v.owner_id_proof
        FROM bookings b
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE b.email = ? AND b.picked_up = 1
    ''', (user_email,))
    ongoing_journeys = cursor.fetchall()

    conn.close()

    return render_template('ongoing_journeys.html', ongoing_journeys=ongoing_journeys)
        
@app.route('/book_vehicle/<int:vehicle_id>', methods=['GET', 'POST'])
def book_vehicle(vehicle_id):
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login as user to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM vehicles WHERE id = ?', (vehicle_id,))
    vehicle = cursor.fetchone()

    if not vehicle:
        flash('Vehicle not found.')
        return redirect(url_for('user_profile'))

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        contact = request.form.get('contact')
        id_proof_file = request.files.get('id_proof')
        license_file = request.files.get('license')
        from_date = request.form.get('from_date')
        from_hour = request.form.get('from_hour')
        from_minute = request.form.get('from_minute')
        from_period = request.form.get('from_period')
        to_date = request.form.get('to_date')
        to_hour = request.form.get('to_hour')
        to_minute = request.form.get('to_minute')
        to_period = request.form.get('to_period')

        # Use logged-in user's email from session instead of form input
        email = session.get('email')

        if not all([full_name, email, contact, id_proof_file, license_file, from_date, from_hour, from_minute, from_period, to_date, to_hour, to_minute, to_period]):
            
            return redirect(url_for('book_vehicle', vehicle_id=vehicle_id))
        # Check if vehicle is available for the requested dates
        cursor.execute('''
            SELECT COUNT(*) as booking_count
            FROM bookings
            WHERE vehicle_id = ?
            AND from_date <= ? AND to_date >= ?
        ''', (vehicle_id, to_date, from_date))
        
        booking_check = cursor.fetchone()
        if booking_check['booking_count'] > 0:
            return render_template('booking.html', vehicle=vehicle, error_message='This vehicle is already booked for the selected dates. Please choose different dates.')
        
        id_proof_filename = secure_filename(id_proof_file.filename)
        id_proof_file.save(os.path.join(app.config['UPLOAD_FOLDER'], id_proof_filename))
        license_filename = secure_filename(license_file.filename)
        license_file.save(os.path.join(app.config['UPLOAD_FOLDER'], license_filename))

        # Convert 12-hour format to 24-hour format
        def convert_to_24_hour(hour, minute, period):
            hour = int(hour)
            if period == 'PM' and hour != 12:
                hour += 12
            elif period == 'AM' and hour == 12:
                hour = 0
            return f"{hour:02d}:{minute}"
            
        from_time = convert_to_24_hour(from_hour, from_minute, from_period)
        to_time = convert_to_24_hour(to_hour, to_minute, to_period)

        # Calculate total rent
        from datetime import datetime
        fmt = '%Y-%m-%d'
        d1 = datetime.strptime(from_date, fmt) 
        d2 = datetime.strptime(to_date, fmt)
        days = (d2 - d1).days + 1
        if days <= 0:
            flash('Invalid date range.')
            return redirect(url_for('book_vehicle', vehicle_id=vehicle_id))
        total_rent = days * vehicle['rent_per_day']

        cursor.execute('''
            INSERT INTO bookings (
                vehicle_id, full_name, email, contact, id_proof, license, from_date, from_time, to_date, to_time, total_rent
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (vehicle_id, full_name, email, contact, id_proof_filename, license_filename, from_date, from_time, to_date, to_time, total_rent))
        conn.commit()
        booking_id = cursor.lastrowid
        conn.close()

        flash('Booking created successfully. Proceed to payment.')
        return redirect(url_for('payment', booking_id=booking_id))
            
    return render_template('booking.html', vehicle=vehicle)


@app.route('/host_profile')
def host_profile():
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))
    username = session.get('username')
    email = None
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT email FROM hosts WHERE id = ?', (session['user_id'],))
    row = cursor.fetchone()
    if row:
        email = row['email']
    
    # Get host's vehicles for management
    cursor.execute('SELECT * FROM vehicles WHERE host_id = ?', (session['user_id'],))
    vehicles = cursor.fetchall()
    
    conn.close()
    return render_template('host_profile.html', username=username, email=email, vehicles=vehicles)

@app.route('/manage_vehicle/<int:vehicle_id>', methods=['GET', 'POST'])
def manage_vehicle(vehicle_id):
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify the vehicle belongs to the host
    cursor.execute('SELECT * FROM vehicles WHERE id = ? AND host_id = ?', (vehicle_id, session['user_id']))
    vehicle = cursor.fetchone()
    
    if not vehicle:
        flash('Vehicle not found or access denied.')
        conn.close()
        return redirect(url_for('host_profile'))
    
    if request.method == 'POST':
        # Update vehicle information
        vehicle_name = request.form.get('vehicle_name')
        brand = request.form.get('brand')
        model_year = request.form.get('model_year')
        rent_per_day = request.form.get('rent_per_day')
        security_deposit = request.form.get('security_deposit')
        minimum_rental_days = request.form.get('minimum_rental_days')
        late_return_charges = request.form.get('late_return_charges')
        location = request.form.get('location')
        pickup_address = request.form.get('pickup_address')
        owner_contact = request.form.get('owner_contact')
        transmission_type = request.form.get('transmission_type')
        fuel_type = request.form.get('fuel_type')
        
        cursor.execute('''
            UPDATE vehicles 
            SET vehicle_name = ?, brand = ?, model_year = ?, rent_per_day = ?, 
                security_deposit = ?, minimum_rental_days = ?, late_return_charges = ?, 
                location = ?, pickup_address = ?, owner_contact = ?, 
                transmission_type = ?, fuel_type = ?
            WHERE id = ? AND host_id = ?
        ''', (
            vehicle_name, brand, int(model_year), float(rent_per_day), 
            float(security_deposit), int(minimum_rental_days), float(late_return_charges),
            location, pickup_address, owner_contact, transmission_type, fuel_type,
            vehicle_id, session['user_id']
        ))
        
        conn.commit()
        conn.close()
        
        flash('Vehicle updated successfully!')
        return redirect(url_for('host_profile'))
    
    conn.close()
    return render_template('manage_vehicle.html', vehicle=vehicle)
        
@app.route('/manage_bookings')
def manage_bookings():
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get all vehicles for the host
    cursor.execute('SELECT * FROM vehicles WHERE host_id = ?', (session['user_id'],))
    vehicles = cursor.fetchall()

    vehicles_with_bookings = []
    for vehicle in vehicles:
        cursor.execute('SELECT * FROM bookings WHERE vehicle_id = ?', (vehicle['id'],))
        bookings = cursor.fetchall()
        vehicles_with_bookings.append({'vehicle_name': vehicle['vehicle_name'], 'brand': vehicle['brand'], 'bookings': bookings})

    conn.close()
    return render_template('manage_bookings.html', vehicles=vehicles_with_bookings)

@app.route('/my_earnings')
def my_earnings():
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Query total rent per vehicle booked by users for this host
    cursor.execute('''
        SELECT v.vehicle_name, v.brand, SUM(b.total_rent) as total_rent
        FROM vehicles v
        JOIN bookings b ON v.id = b.vehicle_id
        WHERE v.host_id = ?
        GROUP BY v.id
    ''', (session['user_id'],))
    earnings_per_vehicle = cursor.fetchall()

    # Calculate total earnings
    cursor.execute('''
        SELECT SUM(b.total_rent) as total_earnings
        FROM vehicles v
        JOIN bookings b ON v.id = b.vehicle_id
        WHERE v.host_id = ?
    ''', (session['user_id'],))
    total_earnings_row = cursor.fetchone()
    total_earnings = total_earnings_row['total_earnings'] if total_earnings_row and total_earnings_row['total_earnings'] else 0

    conn.close()
    return render_template('host_earnings.html', earnings_per_vehicle=earnings_per_vehicle, total_earnings=total_earnings)

        
@app.route('/manage_fleet')
def manage_fleet():
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get host's vehicles for fleet management
    cursor.execute('SELECT * FROM vehicles WHERE host_id = ?', (session['user_id'],))
    vehicles = cursor.fetchall()
    
    conn.close()
    return render_template('manage_fleet.html', vehicles=vehicles)
        
@app.route('/add_vehicle', methods=['GET', 'POST'])
def add_vehicle():
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    if request.method == 'POST':
        vehicle_name = request.form.get('vehicle_name')
        brand = request.form.get('brand')
        model_year = request.form.get('model_year')
        rent_per_day = request.form.get('rent_per_day')
        security_deposit = request.form.get('security_deposit')
        minimum_rental_days = request.form.get('minimum_rental_days')
        late_return_charges = request.form.get('late_return_charges')
        location = request.form.get('location')
        pickup_address = request.form.get('pickup_address')
        owner_contact = request.form.get('owner_contact')
        transmission_type = request.form.get('transmission_type')
        fuel_type = request.form.get('fuel_type')
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')
        vehicle_images_files = request.files.getlist('vehicle_images')
        owner_id_proof_file = request.files.get('owner_id_proof')

        if not all([vehicle_name, brand, model_year, rent_per_day, security_deposit, minimum_rental_days,
                    late_return_charges, location, pickup_address, owner_contact, transmission_type, fuel_type, vehicle_images_files, owner_id_proof_file]):
            flash('Please fill all the fields and upload all required documents.')
            return redirect(url_for('add_vehicle'))

        # Save vehicle images
        vehicle_images_filenames = []
        for file in vehicle_images_files:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            vehicle_images_filenames.append(filename)
        
        # Save owner ID proof
        owner_id_proof_filename = None
        if owner_id_proof_file and owner_id_proof_file.filename:
            owner_id_proof_filename = secure_filename(owner_id_proof_file.filename)
            owner_id_proof_file.save(os.path.join(app.config['UPLOAD_FOLDER'], owner_id_proof_filename))
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Auto-populate latitude/longitude if not provided
        if not latitude or not longitude:
            lat, lng = get_coordinates_from_address(pickup_address)
            if lat and lng:
                latitude = lat
                longitude = lng
        
        cursor.execute('''
            INSERT INTO vehicles (
                host_id, vehicle_name, brand, model_year, rent_per_day, security_deposit,
                minimum_rental_days, late_return_charges, location, pickup_address,
                owner_contact, transmission_type, fuel_type, vehicle_images, owner_id_proof, latitude, longitude
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            session['user_id'], vehicle_name, brand, int(model_year), float(rent_per_day), float(security_deposit),
            int(minimum_rental_days), float(late_return_charges), location, pickup_address,
            owner_contact, transmission_type, fuel_type, ','.join(vehicle_images_filenames), owner_id_proof_filename,
            float(latitude) if latitude else None, float(longitude) if longitude else None
        ))
        conn.commit()
        conn.close()
        
        flash('Vehicle added successfully.')
        return redirect(url_for('host_profile'))
    
    return render_template('add_vehicle.html')

@app.route('/give_car/<int:booking_id>', methods=['POST'])
def give_car(booking_id):
    if 'user_id' not in session or session.get('user_type') != 'host':
        flash('Please login as host to access this page.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Verify that the booking belongs to a vehicle owned by the host
    cursor.execute('''
        SELECT b.id FROM bookings b
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE b.id = ? AND v.host_id = ?
    ''', (booking_id, session['user_id']))
    booking = cursor.fetchone()

    if not booking:
        flash('Invalid booking or access denied.')
        conn.close()
        return redirect(url_for('manage_bookings'))

    # Update the picked_up status to 1
    cursor.execute('UPDATE bookings SET picked_up = 1 WHERE id = ?', (booking_id,))
    conn.commit()
    conn.close()

    flash('Car marked as given to user.')
    return redirect(url_for('manage_bookings'))

# Removed the GET route for /give_car/<booking_id> as per user request
        
@app.route('/test_route')
def test_route():
    return "Test route is working."

@app.route('/about_us')
def about_us():
    return render_template('about_us.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/browse_vehicles')
def browse_vehicles():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch all vehicles
    cursor.execute('SELECT * FROM vehicles')
    vehicles = cursor.fetchall()

    eco_friendly = []
    budget_friendly = []
    premium = []

    for vehicle in vehicles:
        fuel_type = vehicle['fuel_type'].lower() if vehicle['fuel_type'] else ''
        rent = vehicle['rent_per_day'] if vehicle['rent_per_day'] else 0

        if fuel_type == 'electric':
            eco_friendly.append(vehicle)
        elif rent < 5000:
            budget_friendly.append(vehicle)
        else:
            premium.append(vehicle)

    conn.close()
    return render_template('browse_vehicles.html', eco_friendly=eco_friendly, budget_friendly=budget_friendly, premium=premium)

@app.route('/vehicle_details/<int:vehicle_id>')
def vehicle_details(vehicle_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM vehicles WHERE id = ?', (vehicle_id,))
    vehicle = cursor.fetchone()
    conn.close()
    if vehicle is None:
        flash('Vehicle not found.')
        return redirect(url_for('browse_vehicles'))
    return render_template('vehicle_details.html', vehicle=vehicle)

@app.route('/payment/<int:booking_id>')
def payment(booking_id):
    """Display payment page for a specific booking."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch booking details with vehicle information
    cursor.execute('''
        SELECT b.*, v.vehicle_name, v.brand, v.model_year, v.rent_per_day, v.security_deposit
        FROM bookings b
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE b.id = ?
    ''', (booking_id,))
    
    booking = cursor.fetchone()
    conn.close()
    
    if booking is None:
        flash('Booking not found.')
        return redirect(url_for('home'))
    
    # Calculate total amount including security deposit
    total_amount = booking['total_rent'] 
    
    return render_template('payment.html', 
                         booking=booking, 
                         total_amount=total_amount,
                         razorpay_key_id=RAZORPAY_KEY_ID)

@app.route('/check_availability/<int:vehicle_id>')
def check_availability(vehicle_id):
    """Check if vehicle is available for given dates."""
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    
    if not from_date or not to_date:
        return {'available': False, 'message': 'Please select both dates'}
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check for overlapping bookings
    cursor.execute('''
        SELECT COUNT(*) as booking_count
        FROM bookings
        WHERE vehicle_id = ?
        AND from_date <= ? AND to_date >= ?
    ''', (vehicle_id, to_date, from_date))
    
    booking_check = cursor.fetchone()
    conn.close()
    
    if booking_check['booking_count'] > 0:
        return {
            'available': False,
            'message': 'This vehicle is already booked for the selected dates. Please choose different dates.'
        }
    
    return {'available': True, 'message': 'Vehicle is available for these dates'}

@app.route('/payment_success', methods=['POST'])
def payment_success():
    """Handle successful payment completion."""
    razorpay_payment_id = request.form.get('razorpay_payment_id')
    razorpay_order_id = request.form.get('razorpay_order_id')
    razorpay_signature = request.form.get('razorpay_signature')
    booking_id = request.form.get('booking_id')
    
    if not all([razorpay_payment_id, booking_id]):
        flash('Payment processing failed. Please try again.')
        return redirect(url_for('home'))
    
    # Verify payment signature (in production, implement proper verification)
    # For now, we'll accept the payment as successful
    
    flash('Payment completed successfully! Your booking is confirmed.')
    return redirect(url_for('my_bookings'))
            
            
            
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
