# Event Management System

A Flask-based web application for managing and registering for events. 

## Features

* **Public View**: Browse upcoming events with search and date filtering capabilities.
* **User Accounts**: Registration and login system for attendees.
* **User Dashboard**: Users can view the events they've registered for, cancel registrations, and even create their own events.
* **Event Registration**: Users can sign up for events (subject to capacity limits).
* **Admin Panel**: Dedicated admin interface for managing the platform.
  * View platform statistics (total events, users, registrations).
  * Add, edit, and delete events.
  * View users and their registration/creation counts.
  * See who is registered for specific events.

## Technologies Used

* **Backend**: Python, Flask
* **Database**: SQLite
* **Security**: Werkzeug for password hashing

## Getting Started

### Prerequisites

* Python 3.x
* Flask and dependencies listed in `requirements.txt`

### Installation

1. Clone this repository or download the source code.
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Initialize the database (if not already set up). Scripts like `database_setup.py` are provided for schema creation.
4. Run the application:
   ```bash
   python app.py
   ```
5. Access the application in your web browser, typically at `http://127.0.0.1:5006`.

## License

This project is open-source and available under the MIT License.
