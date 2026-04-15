# Yash Pharmacy - Full-Stack E-Commerce

A complete pharmacy e-commerce website with:
- Public landing page
- User registration/login
- Product browsing, search, filters
- Cart and checkout
- Order history
- Secure admin panel for product, order, and user management

## Tech Stack
- Frontend: HTML, CSS, JavaScript
- Backend: Flask (Python)
- Database: SQLite

## Project Structure

```
pharmacy_app/
  app.py
  models.py
  seed.py
  requirements.txt
  README.md
  instance/
  static/
    css/styles.css
    js/main.js
    uploads/
  templates/
    base.html
    index.html
    about.html
    contact.html
    login.html
    register.html
    products.html
    cart.html
    checkout.html
    orders.html
    error.html
    admin/
      login.html
      dashboard.html
      products.html
      product_form.html
      orders.html
      users.html
```

## Setup and Run

1. Open terminal in the `pharmacy_app` folder.
2. Create virtual environment:
   - Windows PowerShell:
     ```powershell
     py -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Seed sample data:
   ```powershell
   python seed.py
   ```
5. Start the app:
   ```powershell
   python app.py
   ```
6. Open browser at:
   - `http://127.0.0.1:5000`

## Demo Credentials
- Admin login:
  - Email: `admin@pharmacy.com`
  - Password: `admin123`

## Features Included
- Session-based authentication
- Form validation and flash messages
- Image upload handling for products
- SQLite database tables:
  - users
  - products
  - orders
  - order_items
- REST-style analytics endpoint for admin:
  - `/api/admin/analytics`
- Dark mode toggle
- Responsive design with modern card-based UI
- Payment simulation during checkout

## Notes
- Replace `SECRET_KEY` in `app.py` for production.
- This is a development-ready template and can be extended with real payment gateways and email notifications.
