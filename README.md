# 🚗 Wheelzy Rentals: A Peer-to-Peer Car Rental System

Wheelzy Rentals is a **Flask + SQL + HTML + CSS** based peer-to-peer car rental system that connects **car owners** with **car renters**.  
Car owners can list their vehicles for rent, while renters can browse, book, and pay securely through the platform.  
The system ensures **document verification, owner approval, secure payments, and automated receipt generation**.

---

## ✨ Features

### 👤 User Features
- **Register/Login** as Car Owner or Car Renter
- **Secure Authentication** with password hashing
- **Role-based Dashboard** (Owner / Renter)
- **Upload & Verify Documents**:
  - Owners: Aadhaar, RC Book, PUC  
  - Renters: Aadhaar, Driving License
- **Browse Available Cars** with details
- **Book Cars** based on availability
- **Payment Integration** with Razorpay
- **Download Receipt** after successful booking

### 🚘 Car Owner Features
- Upload car details (brand, model, year, hourly rent, images)
- Manage listed cars
- Approve/Reject booking requests
- View rental history

### 🧑‍💻 Admin Features
- Manage users (owners & renters)
- Approve/reject suspicious accounts
- Monitor transactions and analytics

---

## 🏗️ Technology Stack

### Frontend
- **HTML5, CSS3, JavaScript**  
- Responsive design for all devices  

### Backend
- **Flask (Python)** for server-side logic  
- **Flask-SQLAlchemy** for ORM and database management  

### Database
- **MySQL** (User details, cars, bookings, payments)  

### Authentication
- **Flask-Login** for user sessions  
- **Bcrypt** for password hashing  

### Payments
- **Razorpay** payment gateway  

---

## 📂 Project Directory Structure

