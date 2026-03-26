from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'super_secret_event_key_123'  # Should be random in production
DB_PATH = 'event_management.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# --- Decorators for authentication ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please log in as an administrator.', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Public Routes ---
@app.route('/')
def index():
    # Show upcoming events
    conn = get_db_connection()
    # Basic filter for events
    search_query = request.args.get('search', '')
    date_filter = request.args.get('date', '')
    
    query = 'SELECT * FROM events WHERE 1=1'
    params = []
    
    if search_query:
        query += ' AND (title LIKE ? OR location LIKE ?)'
        params.extend([f'%{search_query}%', f'%{search_query}%'])
        
    if date_filter:
        query += ' AND date = ?'
        params.append(date_filter)
        
    query += ' ORDER BY date ASC, time ASC'
    
    events = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('index.html', events=events, search=search_query, date_filter=date_filter)

# --- User Authentication ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        try:
            hashed_password = generate_password_hash(password)
            conn.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
                         (name, email, hashed_password))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already exists. Please choose another.', 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            flash('Logged in successfully.', 'success')
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# --- User Actions ---
@app.route('/dashboard')
@login_required
def user_dashboard():
    user_id = session['user_id']
    conn = get_db_connection()
    
    # Get user's registered events
    query = '''
        SELECT events.*, registrations.id as registration_id 
        FROM events 
        JOIN registrations ON events.id = registrations.event_id 
        WHERE registrations.user_id = ?
        ORDER BY events.date ASC, events.time ASC
    '''
    registered_events = conn.execute(query, (user_id,)).fetchall()
    
    # Get user's created events
    created_events = conn.execute('SELECT * FROM events WHERE creator_id = ? ORDER BY date ASC, time ASC', (user_id,)).fetchall()
    conn.close()
    
    return render_template('user_dashboard.html', events=registered_events, created_events=created_events)

@app.route('/event/<int:event_id>/register', methods=['POST'])
@login_required
def register_event(event_id):
    user_id = session['user_id']
    conn = get_db_connection()
    
    # Check if already registered
    existing = conn.execute('SELECT * FROM registrations WHERE user_id = ? AND event_id = ?', 
                            (user_id, event_id)).fetchone()
    
    if existing:
        flash('You are already registered for this event.', 'warning')
    else:
        # Check capacity
        event = conn.execute('SELECT capacity FROM events WHERE id = ?', (event_id,)).fetchone()
        reg_count = conn.execute('SELECT COUNT(*) as count FROM registrations WHERE event_id = ?', 
                                 (event_id,)).fetchone()['count']
                                 
        if event and reg_count < event['capacity']:
            conn.execute('INSERT INTO registrations (user_id, event_id) VALUES (?, ?)', (user_id, event_id))
            conn.commit()
            flash('Successfully registered for the event!', 'success')
        else:
            flash('Event is at full capacity.', 'danger')
            
    conn.close()
    return redirect(url_for('index'))

@app.route('/registration/<int:registration_id>/cancel', methods=['POST'])
@login_required
def cancel_registration(registration_id):
    user_id = session['user_id']
    conn = get_db_connection()
    
    # Ensure this registration belongs to the user
    reg = conn.execute('SELECT * FROM registrations WHERE id = ? AND user_id = ?', 
                       (registration_id, user_id)).fetchone()
    if reg:
        conn.execute('DELETE FROM registrations WHERE id = ?', (registration_id,))
        conn.commit()
        flash('Registration cancelled successfully.', 'info')
    
    conn.close()
    return redirect(url_for('user_dashboard'))

@app.route('/user/event/add', methods=['GET', 'POST'])
@login_required
def user_add_event():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        date = request.form['date']
        time = request.form['time']
        location = request.form['location']
        capacity = request.form['capacity']
        user_id = session['user_id']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO events (title, description, date, time, location, capacity, creator_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (title, description, date, time, location, capacity, user_id))
        conn.commit()
        conn.close()
        
        flash('Your event has been created successfully.', 'success')
        return redirect(url_for('user_dashboard'))
        
    return render_template('user_event_form.html', event=None)

# --- Admin Authentication ---
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        admin = conn.execute('SELECT * FROM admins WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if admin and check_password_hash(admin['password'], password):
            session['admin_id'] = admin['id']
            session['admin_username'] = admin['username']
            flash('Admin logged in successfully.', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials.', 'danger')
            
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_username', None)
    flash('Admin logged out.', 'info')
    return redirect(url_for('index'))

# --- Admin Dashboard and Actions ---
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    
    # Stats
    total_events = conn.execute('SELECT COUNT(*) as count FROM events').fetchone()['count']
    total_users = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    total_registrations = conn.execute('SELECT COUNT(*) as count FROM registrations').fetchone()['count']
    
    # Recent events
    recent_events = conn.execute('SELECT * FROM events ORDER BY id DESC LIMIT 5').fetchall()
    
    conn.close()
    return render_template('admin_dashboard.html', 
                           total_events=total_events,
                           total_users=total_users,
                           total_registrations=total_registrations,
                           recent_events=recent_events)

@app.route('/admin/events')
@admin_required
def admin_events():
    conn = get_db_connection()
    events = conn.execute('''
        SELECT events.*, users.name as creator_name 
        FROM events 
        LEFT JOIN users ON events.creator_id = users.id 
        ORDER BY date DESC
    ''').fetchall()
    
    # Get registration count per event
    events_with_counts = []
    for event in events:
        count = conn.execute('SELECT COUNT(*) as count FROM registrations WHERE event_id = ?', (event['id'],)).fetchone()['count']
        event_dict = dict(event)
        event_dict['registered_count'] = count
        events_with_counts.append(event_dict)
        
    conn.close()
    return render_template('admin_events.html', events=events_with_counts)

@app.route('/admin/event/<int:event_id>/users')
@admin_required
def admin_event_users(event_id):
    conn = get_db_connection()
    event = conn.execute('SELECT * FROM events WHERE id = ?', (event_id,)).fetchone()
    
    users = conn.execute('''
        SELECT users.* 
        FROM users 
        JOIN registrations ON users.id = registrations.user_id 
        WHERE registrations.event_id = ?
    ''', (event_id,)).fetchall()
    
    conn.close()
    return render_template('admin_event_users.html', event=event, users=users)

@app.route('/admin/event/add', methods=['GET', 'POST'])
@admin_required
def add_event():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        date = request.form['date']
        time = request.form['time']
        location = request.form['location']
        capacity = request.form['capacity']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO events (title, description, date, time, location, capacity)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, description, date, time, location, capacity))
        conn.commit()
        conn.close()
        
        flash('Event added successfully.', 'success')
        return redirect(url_for('admin_events'))
        
    return render_template('event_form.html', event=None)

@app.route('/admin/event/<int:event_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_event(event_id):
    conn = get_db_connection()
    event = conn.execute('SELECT * FROM events WHERE id = ?', (event_id,)).fetchone()
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        date = request.form['date']
        time = request.form['time']
        location = request.form['location']
        capacity = request.form['capacity']
        
        conn.execute('''
            UPDATE events 
            SET title = ?, description = ?, date = ?, time = ?, location = ?, capacity = ?
            WHERE id = ?
        ''', (title, description, date, time, location, capacity, event_id))
        conn.commit()
        conn.close()
        
        flash('Event updated successfully.', 'success')
        return redirect(url_for('admin_events'))
        
    conn.close()
    return render_template('event_form.html', event=event)

@app.route('/admin/event/<int:event_id>/delete', methods=['POST'])
@admin_required
def delete_event(event_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM registrations WHERE event_id = ?', (event_id,))
    conn.execute('DELETE FROM events WHERE id = ?', (event_id,))
    conn.commit()
    conn.close()
    
    flash('Event deleted successfully.', 'success')
    return redirect(url_for('admin_events'))

@app.route('/admin/users')
@admin_required
def admin_users():
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users ORDER BY id DESC').fetchall()
    
    users_with_counts = []
    for user in users:
        count = conn.execute('SELECT COUNT(*) as count FROM registrations WHERE user_id = ?', (user['id'],)).fetchone()['count']
        created_count = conn.execute('SELECT COUNT(*) as count FROM events WHERE creator_id = ?', (user['id'],)).fetchone()['count']
        user_dict = dict(user)
        user_dict['registered_count'] = count
        user_dict['created_count'] = created_count
        users_with_counts.append(user_dict)
        
    conn.close()
    return render_template('admin_users.html', users=users_with_counts)

if __name__ == '__main__':
    # Run on port 5006 as requested
    app.run(host='127.0.0.1', port=5006, debug=True)
