# 🎓 Student Marketplace

A web-based marketplace designed specifically for students to **buy and sell products within their student community**.

The platform provides students with a simple and secure way to list items they no longer need, discover products from other students, and make payments through PayPal.

---

## 📌 Overview

**Student Marketplace** is a Django-based e-commerce platform where students can act as both **buyers and sellers**.

Instead of using a general marketplace, students can use a dedicated platform to trade items such as:

* 📚 Books and study materials
* 💻 Electronics
* 🎒 Bags and accessories
* 🪑 Furniture
* 👕 Clothing
* 📦 Other student-related items

Each seller can connect their own PayPal account, allowing payments for their products to be associated with the correct seller.

---

## ✨ Features

### 👤 Student Accounts

* Student registration and login
* User authentication
* Students can act as both buyers and sellers
* Manage personal account information

### 🛍️ Product Marketplace

* Browse available products
* View product details
* Search for products
* View product price and seller information
* Sellers can add, edit, and remove their products

### 💰 Payment Integration

* PayPal Sandbox integration
* Sellers can connect their PayPal account
* Payments are associated with the seller of the purchased product
* Designed to support marketplace-style payments

### 🏷️ Selling Products

Students can:

1. Choose **Sell**
2. Add product information
3. Upload product images
4. Set a price
5. Connect their PayPal account
6. Publish the product

### 🛒 Buying Products

Students can:

1. Browse products
2. Open a product
3. Add it to their cart
4. Proceed to checkout
5. Pay using PayPal

---

## 🏗️ Technology Stack

| Technology         | Purpose               |
| ------------------ | --------------------- |
| **Python**         | Backend programming   |
| **Django**         | Web framework         |
| **PostgreSQL**     | Database              |
| **HTML**           | Page structure        |
| **CSS**            | Styling               |
| **JavaScript**     | Frontend interactions |
| **PayPal Sandbox** | Payment testing       |

---

## 📂 Project Structure

```text
student-marketplace/
│
├── manage.py
│
├── project/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── accounts/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│
├── products/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│
├── orders/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│
├── payments/
│   ├── views.py
│   ├── urls.py
│   └── services.py
│
├── templates/
│
├── static/
│
├── media/
│
├── requirements.txt
│
└── README.md
```

> The exact structure may differ depending on the current implementation of the project.

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd student-marketplace
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**macOS/Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file and add the required configuration:

```env
SECRET_KEY=your_secret_key

DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432

PAYPAL_CLIENT_ID=your_paypal_client_id
PAYPAL_CLIENT_SECRET=your_paypal_client_secret
```

Do **not** commit your `.env` file or secret credentials to GitHub.

---

## 🗄️ Database Setup

Create the PostgreSQL database and configure the database settings.

Then run:

```bash
python manage.py makemigrations
python manage.py migrate
```

Create an admin account:

```bash
python manage.py createsuperuser
```

---

## ▶️ Running the Project

Start the Django development server:

```bash
python manage.py runserver
```

Then open:

```text
http://127.0.0.1:8000/
```

---

## 💳 PayPal Sandbox

The project uses **PayPal Sandbox** for testing payments without using real money.

The general payment flow is:

```text
Student
   │
   ▼
Select Product
   │
   ▼
Add to Cart
   │
   ▼
Checkout
   │
   ▼
PayPal
   │
   ▼
Payment Successful
   │
   ▼
Order Created
```

For marketplace payments, the product is associated with its seller, so the payment process can identify **which seller should receive the payment**.

---

## 🔄 Marketplace Flow

### Seller Flow

```text
Login
  ↓
Sell Product
  ↓
Enter Product Details
  ↓
Connect PayPal
  ↓
Publish Product
  ↓
Receive Orders
```

### Buyer Flow

```text
Login
  ↓
Browse Products
  ↓
Select Product
  ↓
Add to Cart
  ↓
Checkout
  ↓
Pay with PayPal
  ↓
Order Confirmation
```

---

## 🔐 Security

The project follows Django's built-in security mechanisms, including:

* User authentication
* CSRF protection
* Password hashing
* Django ORM for database operations
* Environment variables for sensitive credentials
* PayPal Sandbox for payment testing

Sensitive information such as database passwords, Django secret keys, and PayPal credentials should never be committed to the repository.

---

## 🚀 Future Improvements

Possible future features include:

* ⭐ Product reviews and ratings
* 💬 Buyer-seller messaging
* 🔔 Notifications
* ❤️ Wishlist
* 🔎 Advanced product filtering
* 📍 Campus/location-based listings
* 📦 Order tracking
* 🛡️ Seller verification
* 📱 Responsive mobile interface
* 🏫 College-specific marketplaces

---

## 🎯 Project Goal

The main goal of Student Marketplace is to create a **student-focused platform where students can easily buy and sell useful items within their community**.

It aims to make student-to-student commerce:

**Simple • Affordable • Convenient • Community-focused**

---

## 👩‍💻 Contributors

Developed as a student software project.

**Project:** Student Marketplace
**Backend:** Django
**Database:** PostgreSQL
**Payment:** PayPal Sandbox

---

## 📄 License

This project is developed for educational purposes.
