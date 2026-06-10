# Room Booking System

## Overview

The Room Booking System is a web-based application that allows users to view, create, edit, and manage room bookings through an intuitive interface. The application is built using FastAPI, MongoDB, Firebase Authentication, HTML, CSS, and JavaScript.

This project was developed to demonstrate full-stack web development skills, including backend API development, database integration, user authentication, and responsive frontend design.

---

## Features

* User authentication using Firebase
* Create new room bookings
* View existing bookings
* Edit booking details
* Manage room availability
* FastAPI backend with server-side rendering
* MongoDB database integration
* Responsive user interface
* Real-time booking management

---

## Technology Stack

### Backend

* FastAPI
* Python
* Uvicorn

### Frontend

* HTML5
* CSS3
* JavaScript

### Database

* MongoDB Atlas

### Authentication

* Firebase Authentication

---

## Project Structure

```text
Room_booking_System/
│
├── main.py
├── requirements.txt
├── .gitignore
│
├── templates/
│   ├── main.html
│   └── editBooking.html
│
├── static/
│   ├── styles.css
│   └── firebase-login.js
│
└── README.md
```

---

## Installation

### Clone the Repository

```bash
git clone https://github.com/SDongare178/Room_booking_system.git
cd Room_booking_system
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

### Activate the Virtual Environment

Windows:

```bash
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file in the project root.

```env
MONGODB_URI=your_mongodb_connection_string
```

Replace the value with your own MongoDB Atlas connection string.

---

## Running the Application

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Open your browser and navigate to:

```text
http://127.0.0.1:8000
```


## Author

Sudhansh Dongare

GitHub: https://github.com/SDongare178
