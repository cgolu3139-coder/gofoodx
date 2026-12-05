# GoFoodX — Online Food Ordering (Full Build)

A complete Django implementation covering the original SRD scope plus every
feature requested along the way.

## Apps included

| App          | What it does |
|--------------|--------------|
| `accounts`   | Register, login/logout, profile, change password |
| `menu`       | Categories & menu items, search/filter, ratings display, full admin CRUD |
| `cart`       | Database-backed cart per logged-in user |
| `orders`     | Checkout, coupon codes, estimated delivery time, order tracking timeline, cancellation with automatic refunds, order history |
| `payments`   | Real Stripe Checkout **and** Razorpay Checkout, webhook + signature verification, refunds on cancellation |
| `promotions` | Coupon codes — percent or flat discount, min order value, expiry, usage limits |
| `delivery`   | Delivery-staff dashboard: accept ready orders, mark delivered |
| `reviews`    | 1–5 star ratings + comments, only from customers who actually received the dish |
| `analytics`  | Staff-only sales dashboard: revenue, orders by status, top-selling items, 7-day revenue trend, top coupons |
| `restaurant` | Single business profile (name, address, hours, logo) shown in navbar/footer + an About page |

Email notifications (order confirmation + status-change emails) are wired in
via Django signals — no separate app, just settings + `orders/emails.py` +
`orders/signals.py`.

## Setup

```bash
cd foodhub
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# edit .env: secret key, Stripe/Razorpay TEST keys, email settings (optional)

python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_menu          # adds sample categories + dishes
python manage.py runserver
```

Visit:
- `http://127.0.0.1:8000/` — storefront
- `http://127.0.0.1:8000/admin/` — admin CRUD for everything
- `http://127.0.0.1:8000/analytics/` — sales dashboard (staff only)
- `http://127.0.0.1:8000/about/` — restaurant info page
- `http://127.0.0.1:8000/delivery/` — delivery staff dashboard

## Feature-by-feature setup notes

### Menu images
`/admin/` → Menu items → edit → upload an Image field. Shows automatically
on menu list, detail page, and cart.

### Coupons
`/admin/` → Promotions → Coupons → Add. Example: code `WELCOME10`, type
"Percentage", value `10`. Customers enter the code at checkout and click
**Apply** before placing the order.

### Delivery staff
No public signup — onboarded by admin:
1. `/admin/` → Users → Add → create a login for them
2. `/admin/` → Delivery → Delivery personnels → Add → link that user

Flow: customer orders → admin sets order status to **Ready** → delivery
staff sees it in their dashboard → **Accept & Deliver** → **Mark as Delivered**.

### Order cancellation & refunds
Customers can cancel from the order tracking page, but only while status is
still **Received** (before the kitchen starts preparing). If the order was
paid online, cancelling automatically calls the Stripe/Razorpay refund API
using your configured live/test keys. If the refund call fails for any
reason, the order still cancels and a message tells the customer/you that
manual processing is needed.

### Estimated delivery time
Calculated automatically at checkout: the longest `preparation_time` among
the ordered dishes, plus a 20-minute delivery buffer. Shown on the order
tracking page until the order is delivered or cancelled.

### Email notifications
Optional — if you don't set `EMAIL_HOST` in `.env`, emails just print to
your terminal instead of actually sending (safe default for development).
To send real emails, fill in `EMAIL_HOST`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD` in `.env` (e.g. Gmail SMTP with an app password).
Customers get an email when they place an order and whenever its status
changes (including via the admin or the delivery dashboard).

### Analytics dashboard
Staff-only (`user.is_staff`). Shows total revenue (paid orders only), order
counts by status, top 5 best-selling dishes, a 7-day revenue trend, and top
coupon usage — all pure server-rendered HTML/CSS bars, no JavaScript charting
library needed.

### Restaurant info
`/admin/` → Restaurant → Restaurant Info → Add (only one row is allowed).
Fill in name, address, phone, hours. Shows in the navbar brand, footer
(with a live Open/Closed badge based on your set hours), and the `/about/`
page.

## Payment gateway notes

Set `PAYMENT_GATEWAY=stripe` or `PAYMENT_GATEWAY=razorpay` in `.env`.
Get free test-mode keys from:
- Stripe: https://dashboard.stripe.com/test/apikeys (test card `4242 4242 4242 4242`)
- Razorpay: https://dashboard.razorpay.com/app/keys (test card `4111 1111 1111 1111`)

Without any gateway keys configured, customers can still order using
**Cash on Delivery**.

## Order status workflow

`received → preparing → ready → out_for_delivery → delivered` (or `cancelled`).
Admins update status from `/admin/` → Orders, or delivery staff move it
along via their dashboard.

## Not included (intentionally out of scope)

- Multi-restaurant marketplace (multiple independent restaurants with
  separate menus/owners) — this build assumes a single restaurant, which is
  what "Restaurant Info" reflects. A true multi-restaurant model would
  require reworking cart/checkout to handle mixed-vendor orders.
- Celery/Redis background task queue (emails and refunds currently run
  synchronously in the request — fine for an MVP, worth revisiting at scale)
- Production deployment config (Postgres, static file hosting, HTTPS, etc.)

Ask and I can build any of these next.

---

## Deploying on Render.com

This project is already Render-ready (gunicorn, WhiteNoise, Postgres via
`DATABASE_URL`, `build.sh`, migrations included).

1. Push this folder to a GitHub repo (`.env`, `db.sqlite3`, `venv/` are
   git-ignored; the `migrations/` folders MUST be committed, they are).
2. Render → **New → PostgreSQL** → copy the *Internal Database URL*.
3. Render → **New → Web Service** → connect the repo, then set:
   - Build Command: `./build.sh`
   - Start Command: `gunicorn foodhub.wsgi:application`
4. Environment variables:
   - `DATABASE_URL` = the Internal Database URL
   - `DJANGO_SECRET_KEY` = any long random string
   - `DJANGO_DEBUG` = `False`
   - `PAYMENT_GATEWAY` = `razorpay` (plus `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET`)
5. After the first deploy, open the service **Shell** and run:
   `python manage.py createsuperuser` and `python manage.py seed_menu`

Note: Render's disk is ephemeral, so images uploaded via /admin/ are lost on
redeploy. Use a persistent disk or an image host (Cloudinary/S3) for them.
