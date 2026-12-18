# DBMS Mini Project

A Flask-based web application for a canteen/food ordering system with student login, menu browsing, order placement, feedback submission, and an admin dashboard.

## Features

- User registration and login
- Menu viewing with item availability and pricing
- Order placement with balance checking and payment mode selection
- Order history and status tracking
- Feedback submission
- Admin panel for managing orders, menu items, and user balances

## Tech Stack

- Python
- Flask
- MySQL Connector for Python
- MySQL database
- HTML/CSS templates

## Project Structure

- app.py - Main Flask application and route handlers
- templates/ - HTML pages for login, registration, menu, orders, feedback, and admin dashboard
- static/ - CSS styles
- requirements.txt - Python dependencies

## Prerequisites

Make sure you have:

- Python 3.8+
- MySQL Server installed and running
- A database named dbms_minip

## Installation

1. Clone or open the project folder.
2. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Activate the virtual environment:

   On Windows:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Database Setup

The application expects a MySQL database with the following connection details:

- Host: localhost
- User: root
- Password: mithun123
- Database: dbms_minip

You may need to create the required tables and stored procedure used by the app before running it.

## Running the Application

Start the Flask app:

```bash
python app.py
   ```

Then open:

```text
http://127.0.0.1:5000/
```

## Notes

- The application uses hardcoded database credentials in app.py. Update them if your MySQL setup uses different values.
- The admin dashboard is protected and requires an Admin role user.

## License

This project is for educational purposes as a DBMS mini project. 
