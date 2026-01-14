# Moneta - Investment Portfolio Tracker

## Overview

Moneta is a fintech-style investment portfolio tracking application with multi-regional support. It allows users to manage deposits, withdrawals, and investments across different Latin American regions (Colombia, Peru, Dominican Republic, Mexico). The app features a dark-themed "Digital Twilight" financial dashboard with animated UI, transaction history, and user authentication.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Application Stack
- **Framework**: Python Flask with server-side templates
- **Database**: SQLite with Flask-SQLAlchemy ORM
- **Session Management**: Flask session with secure secret key from environment variable
- **Password Security**: Werkzeug password hashing (generate_password_hash, check_password_hash)

### Frontend
- **Templating**: Jinja2 render_template_string
- **Styling**: Premium "MONETA ICT" theme (Navy Blue #0b1120, Gold #FFD700, Card Dark #1a1a2e)
- **Animations**: Animate.css for slide-in effects
- **Notifications**: SweetAlert2 for popup alerts
- **Font**: Poppins (Google Fonts)
- **Client Storage**: localStorage for payment methods configuration

### Database Models
- **User**: id, username, password, phone, country_code, region, balance, invested, total_earned, is_admin, invite_code
- **Transaction**: id, user_id, type, amount, method, proof, status, date

### Authentication System
- **Phone-based login**: Users authenticate with country_code + phone + password + CAPTCHA
- **Country codes supported**: +57 (Colombia), +51 (Peru), +1 (Dominican Rep), +52 (Mexico)
- **CAPTCHA**: 4-character alphanumeric code required for login/registration
- **Invite codes**: Required for registration, validated against whitelist (MONETA2026, MONETAVIP, PREMIUM2026)
- **Admin login**: Separate /admin-login route with username/password (admin/admin123)

### Key Routes
- `/`: Main authentication page with login/register tabs
- `/admin-login`: Separate admin login page
- `/dashboard`: Main user dashboard with balance card
- `/deposit`: Deposit page with bank transfer and USDT info
- `/withdraw`: Withdrawal page with saved payment methods integration
- `/payment-methods`: Payment methods configuration (localStorage based)
- `/admin`: Admin panel for transaction approval

### Payment Methods Feature
- Accessed via "Configurar Metodos de Pago" button on dashboard
- Supports two method types:
  - **Bank Transfer**: Banco, Tipo de Cuenta, Numero de Cuenta, Titular, Documento/ID
  - **USDT (BEP20)**: Network (auto-filled), Wallet Address
- Data stored in localStorage under key `userPaymentMethods_{userId}`
- Methods displayed on withdraw page with dropdown selection

### Regional Configuration
The app supports multiple Latin American regions with region-specific:
- Currency symbols and formatting (COP, PEN, DOP, MXN)
- Bank transfer information for deposits:
  - **Colombia (CO)**: Bancolombia, Jose Jimenez, Account: 00100007120, Ahorro
  - **Peru (PE)**: Plin, CASTILLO BLAYDER, Account: 953401571, Movil
  - **Dominican Rep. (DO)**: USDT only
  - **Mexico (MX)**: USDT only
- USDT Wallet: 0xa1b498b062bc8fe0fdb6b6633519e7970e5f7eb8 (BEP20)

### Admin Panel
- Access: admin / admin123
- View pending transactions (deposits and withdrawals)
- Approve or reject transactions
- User count and pending count display

## File Structure

- `main.py`: Main Flask application with all routes, models, and templates
- `instance/moneta.db`: SQLite database file

## Environment Variables

- `SESSION_SECRET`: Secret key for Flask session (optional, has fallback)
