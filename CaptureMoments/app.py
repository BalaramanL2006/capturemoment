from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import uuid
import logging
import os

app = Flask(__name__)
app.secret_key = 'capture_moments_secret'

# SQLite Database Setup
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capturemoments.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        fullname TEXT NOT NULL,
        email TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS bookings (
        booking_id TEXT PRIMARY KEY,
        username TEXT NOT NULL,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        event_type TEXT NOT NULL,
        photographer TEXT NOT NULL,
        start_date TEXT NOT NULL,
        booking_date TEXT NOT NULL,
        status TEXT NOT NULL
    )''')
    conn.commit()
    conn.close()

init_db()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('home'))
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'username' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        fullname = request.form['fullname']
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        try:
            conn = get_db()
            user = conn.execute('SELECT username FROM users WHERE username = ?', (username,)).fetchone()
            if user:
                conn.close()
                flash('Username already exists!', 'error')
                return redirect(url_for('signup'))
            conn.execute('INSERT INTO users (username, password, fullname, email, created_at) VALUES (?, ?, ?, ?, ?)',
                         (username, generate_password_hash(password), fullname, email, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            logger.error(f"Database error during signup: {e}")
            flash('An error occurred during registration.', 'error')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        try:
            conn = get_db()
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
            conn.close()
            if user and check_password_hash(user['password'], password):
                session['username'] = username
                session['fullname'] = user['fullname']
                flash('Login successful!', 'success')
                return redirect(url_for('home'))
            else:
                flash('Invalid username or password', 'error')
        except Exception as e:
            logger.error(f"Database error during login: {e}")
            flash('An error occurred during login.', 'error')
    return render_template('login.html')

@app.route('/home')
def home():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', fullname=session['fullname'])

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/photographers')
def photographers():
    return render_template('photographers.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if 'username' not in session:
        flash('Please login to book a photographer', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        try:
            booking_id = str(uuid.uuid4())
            conn = get_db()
            conn.execute('INSERT INTO bookings (booking_id, username, name, email, event_type, photographer, start_date, booking_date, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                         (booking_id, session['username'], request.form['name'], request.form['email'],
                          request.form['event_type'], request.form['photographer'],
                          request.form['start_date'], datetime.now().isoformat(), 'Confirmed'))
            conn.commit()
            conn.close()
            logger.info(f"Booking created with ID: {booking_id}")
            return redirect(url_for('success'))
        except Exception as e:
            logger.error(f"Error in booking form: {e}")
            flash('An error occurred. Please try again.', 'error')
    return render_template('booking.html')

@app.route('/success')
def success():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('success.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('fullname', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)