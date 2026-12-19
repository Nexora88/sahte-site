# SahteSite — Vulnerable E-commerce Lab

A realistic Turkish demo storefront intentionally containing **training-only web security flaws**. It is designed for local practice on your own machine, not as a deployable shop.

## Safety first
- Binds to **127.0.0.1 only**. Do not expose it to a LAN, public IP, reverse proxy or hosting provider.
- Uses fictional products, users and orders; no payment processor, email delivery, external API or real customer data.
- Use only the seeded demo accounts and dummy values.
- The app is deliberately insecure. Never reuse its code, secrets, database or configuration in production.
- Run in a disposable environment and remove the SQLite database after practice.

## Run
Python 3.11+:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

Seeded accounts (all passwords are intentionally weak lab-only values):
- admin / admin123
- ayse / 123456
- mehmet / password

## Lab map
1. Product search — unsafe SQL query construction (SQL injection).
2. Product review — unsafe HTML rendering (stored XSS).
3. Search results — unsafe reflected HTML rendering (reflected XSS).
4. Order detail — missing object-level authorization (IDOR).
5. Profile update — mass assignment of a role field.
6. Login — weak demo password policy and predictable secret configuration.
7. Admin route — role check exists, but role escalation in profile flow undermines it.

The vulnerabilities are intentionally present and clearly documented in `LAB_GUIDE.md`. The app includes no real payment or credential collection.

## Reset
Stop the app and delete `instance/shop.db`; it will be recreated and seeded at next start.
