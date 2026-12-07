# Online Appointment Booking System

A full-stack web application where patients can book doctor appointments online and an admin can manage all bookings. Built with **Flask** and **SQLite**.

## Features
- Book appointments with a choice of doctor, date and time slot
- Live availability: booked and past time slots are hidden automatically (AJAX)
- Double-booking prevention enforced by a database `UNIQUE` constraint
- Server-side validation (name, email, 10-digit phone, no past dates, no Sundays)
- Booking confirmation page with booking ID
- Password-protected admin dashboard to view and cancel appointments
- Automated tests with pytest (7 tests)
- Responsive UI

## Tech Stack
Python, Flask, SQLite, Jinja2, HTML, CSS, JavaScript, pytest

## Project Structure
```
├── app.py              # routes, validation, database logic
├── templates/          # Jinja2 HTML pages
├── static/style.css    # styling
├── tests/test_app.py   # pytest test suite
└── requirements.txt
```

## How to Run
```bash
git clone https://github.com/vamsimeenan/online-appointment-booking.git
cd online-appointment-booking
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

**Admin dashboard:** http://127.0.0.1:5000/admin/login (default password `admin123`).
Set your own with the `ADMIN_PASSWORD` and `SECRET_KEY` environment variables.

## Run Tests
```bash
python -m pytest
```

## Future Improvements
- Email/SMS confirmation and reminders
- Patient login and "my appointments" page
- Deploy on Render/Railway with PostgreSQL

## Author
**vamsimeenan**  
NIT Andhra Pradesh  
Email: vamsimeenanravuri@gmail.com  
GitHub: https://github.com/vamsimeenan
