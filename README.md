# Student Marketplace

A full-stack campus marketplace separated into an independent static **Vanilla HTML/CSS/JS frontend** (deployable on **Vercel**) and a **Django backend** (deployable on **Render** with **Render PostgreSQL**).

## Project Structure

```text
student_marketplace/
├── frontend/                  # Static Vanilla HTML/CSS/JS (Vercel)
│   ├── index.html
│   ├── browse.html
│   ├── search.html
│   ├── buy.html
│   ├── sell.html
│   ├── profile.html
│   ├── login.html
│   ├── signup.html
│   ├── vercel.json
│   ├── .env.example
│   ├── css/
│   ├── js/
│   └── assets/pics/
├── backend/                   # Django REST-free JSON API + Admin + PayPal callbacks (Render)
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── student_marketplace/
│   ├── App/
│   ├── accounts/
│   └── media/images/
├── .gitignore
└── README.md
```

## Local Development

### 1. Backend (Django + PostgreSQL)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Skip if backend/.env already exists; fill in your DB & PayPal credentials
python manage.py migrate
python manage.py runserver 8000
```

### 2. Frontend (Static HTML/CSS/JS)

```bash
cd frontend
cp js/env.example.js js/env.js
# Set BACKEND_API_URL in js/env.js to your local Django server (e.g. http://127.0.0.1:8000)
python3 -m http.server 5500
```

## Deployment

- **Backend (Render)**:
  - Root Directory: `backend`
  - Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
  - Start Command: `gunicorn student_marketplace.wsgi:application`
- **Frontend (Vercel)**:
  - Root Directory: `frontend`
  - Environment Variable: `BACKEND_API_URL=https://your-render-service.onrender.com`
  - Uses `frontend/vercel.json` (`outputDirectory: "."`) to generate `js/env.js` without Node.js.
