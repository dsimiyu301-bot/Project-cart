# ProjectKart

**A Jumia/Kilimall-inspired portfolio storefront where the “products” are websites and business systems.**

Built for **Daniel Wanjala Simiyu** — Full-Stack Web Developer, Kitale, Trans Nzoia County, Kenya.

Clients can browse fixed-price project packages, compare delivery timelines, add one or more projects to a cart, and send a request. The request is saved in SQLite and a pre-filled WhatsApp message is created so the conversation can continue immediately. Daniel can manage projects, orders and custom briefs from a password-protected admin dashboard.

![ProjectKart storefront preview](docs/preview.png)

---

## 1. What is included

### Storefront

- Jumia-style orange header, search bar, category navigation, cart badge and promo banners
- 14 seeded project packages across 7 categories
- Project cards with price, delivery days, tech stack, badges, live-demo links and “Add to cart”
- Project detail pages with features, inclusions, deposit amount, timeline and a WhatsApp enquiry button
- Category, budget and delivery-time filters plus sorting
- Persistent cart using browser `localStorage`
- Checkout form that creates an order request (no online payment)
- Success page with an order reference and a pre-filled WhatsApp handoff
- Custom project brief form
- Mobile responsive layout
- Local SVG cover art (no external image service required)
- 404 page, security headers, basic accessibility and reduced-motion support

### Admin dashboard

- Password-protected sign-in
- Overview cards: orders, new orders, pipeline value, custom briefs, live projects
- Create, edit, publish/hide and delete projects
- Change price, old price, delivery time, revisions, support period, features, tech stack, image and badge
- View order requests with client details, selected projects, totals, deposit and notes
- Update order status (New → Contacted → In progress → Delivered / Cancelled)
- View custom briefs and update their status
- Change the admin password
- Mobile-friendly off-canvas admin navigation

### Backend

- Python 3 + Flask
- SQLite database (no separate database server needed)
- Server-side price calculation — the browser cannot change the order total
- Input validation for names, email, Kenyan phone numbers, cart items and project data
- CSRF protection for admin write operations
- Salted password hashes via Werkzeug
- Session-based admin authentication
- Honeypot fields on public forms
- Responsive JSON API
- Security headers and CSP

---

## 2. Quick start

### Requirements

- Python **3.10+** (3.12 recommended)
- VS Code (or any editor)
- A browser

### Windows (PowerShell)

Open the project folder in VS Code, then open **Terminal → New Terminal** and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

If PowerShell blocks the activation script, run this once in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open:

- Storefront: <http://127.0.0.1:5000>
- Admin: <http://127.0.0.1:5000/admin/login>

The first run automatically creates `instance/projectkart.sqlite3`, seeds the demo projects and creates the admin account.

### Default admin login

```text
Email:    admin@projectkart.co.ke
Password: Admin@1234
```

> **Change this password immediately.** Sign in → **Settings** → **Change password**.  
> If you deploy the site, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` **before the first run**, then delete the demo password from your notes.

---

## 3. How the order flow works

1. A client adds one or more projects to the cart.
2. The cart page refreshes item prices and delivery times from the server.
3. The client fills in name, phone, email and optional notes at checkout.
4. The server recalculates the subtotal, 30% deposit and cumulative build time from the database.
5. The request is saved with a reference such as `PK-261111-89B576CC`.
6. The success page prepares a WhatsApp message containing the project list, total, deposit and client details.
7. Daniel receives the request in the admin dashboard and continues the conversation on WhatsApp.

**No card or M-Pesa details are collected by this site.** The site is an enquiry/ordering system; payment is agreed after the scope is confirmed.

The 30% deposit is calculated as follows:

```python
DEPOSIT_RATE = 0.30
deposit = ceil((price * 0.30) / 100) * 100
```

Change `DEPOSIT_RATE` at the top of `app.py` if you want a different policy.

---

## 4. Project structure

```text
projectkart/
├── app.py                     # Flask routes, API, auth, database seeding
├── schema.sql                 # SQLite table definitions
├── wsgi.py                    # Production WSGI entry point
├── requirements.txt
├── .env.example               # Copy to .env for configuration
├── .gitignore
├── README.md
├── instance/
│   ├── projectkart.sqlite3    # Created automatically (ignored by git)
│   └── secret_key             # Generated automatically (ignored by git)
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── _project_card.html
│   ├── _icons.html
│   ├── project.html
│   ├── cart.html
│   ├── checkout.html
│   ├── success.html
│   ├── custom.html
│   ├── admin_login.html
│   ├── admin.html
│   └── 404.html
├── static/
│   ├── css/
│   │   ├── style.css
│   │   └── admin.css
│   ├── js/
│   │   ├── store.js           # Shared cart engine + toast
│   │   ├── home.js
│   │   ├── project.js
│   │   ├── cart.js
│   │   ├── checkout.js
│   │   ├── custom.js
│   │   ├── success.js
│   │   ├── admin-login.js
│   │   └── admin.js
│   └── img/
│       ├── logo.svg
│       ├── project-placeholder.svg
│       ├── projects/*.svg     # 14 original project covers
│       └── ...
├── tools/
│   └── generate_covers.py     # Regenerates the SVG cover art
├── tests/
│   └── test_projectkart.py    # Standard-library integration tests
└── docs/
    └── preview.png
```

---

## 5. Managing the shop

1. Sign in at `/admin/login`.
2. Go to **Projects**.
3. Click **Add project**.
4. Fill in the name, category, tagline, description, price, delivery days, features and image path. Add the working project's secure `https://` URL in **Live project URL** if there is a demo to show.
5. Tick **Visible on the storefront** and optionally **Feature on the home page**.
6. Save. The storefront updates immediately.

When a live project URL is set, visitors can open it from the project card, project details page, and cart. Links open in a new tab. Leave the field blank for projects that do not have a public demo.

### Adding a project image

Put an image in:

```text
static/img/projects/my-project.svg
```

Then enter this in the image field:

```text
/static/img/projects/my-project.svg
```

You can also use a full `https://` image URL. The admin API does not accept `http://` URLs because the site’s CSP allows secure images only.

### Changing prices

All prices are in **Kenyan shillings (KSh)** and stored as whole numbers. Update them from the admin dashboard at any time. The cart and order calculations use the current database price.

### Resetting the demo data

This is destructive — it deletes orders, projects, admin users and custom briefs, then reseeds the demo:

```powershell
python -m flask --app app reset-db
```

To seed without deleting existing records:

```powershell
python -m flask --app app init-db
```

### Run the tests

The test suite uses Python’s built-in `unittest` and a temporary database, so it does not touch your live orders:

```powershell
python -m unittest discover -s tests -v
```

It checks page rendering for every project, server-side order totals, validation, custom briefs, admin login, CSRF protection and project CRUD.

---

## 6. Changing Daniel’s details, colours and content

### Contact details and WhatsApp

The values are at the top of `app.py`:

```python
OWNER = {
    "name": "Daniel Wanjala Simiyu",
    "short_name": "Daniel Simiyu",
    "role": "Full-Stack Web Developer",
    "location": "Kitale, Trans Nzoia County",
    "email": os.environ.get("CONTACT_EMAIL", "dsimiyu301@gmail.com"),
    "phone_display": os.environ.get("CONTACT_PHONE_DISPLAY", "0727 303 107"),
    "phone_tel": os.environ.get("CONTACT_PHONE_TEL", "+254727303107"),
    "whatsapp": os.environ.get("WHATSAPP_NUMBER", "254727303107"),
}
```

You can edit these directly, or set the matching variables in `.env`:

```env
CONTACT_EMAIL=dsimiyu301@gmail.com
CONTACT_PHONE_DISPLAY=0727 303 107
CONTACT_PHONE_TEL=+254727303107
WHATSAPP_NUMBER=254727303107
```

### Colours and typography

Open `static/css/style.css`. The design tokens are at the top:

```css
:root {
  --orange: #f68b1e;
  --orange-700: #b85f06;
  --navy: #16202e;
  --amber: #ffc247;
  --green: #0f7a5a;
  --font: "Segoe UI Variable", "Segoe UI", Inter, Arial, sans-serif;
}
```

Changing those variables updates most of the storefront. Admin colours live in `static/css/admin.css` and reuse the same variables.

### Regenerating the project covers

The covers are local SVG files, so they work without internet access:

```powershell
python tools/generate_covers.py
```

Edit the `PROJECTS` list in that script to change titles, palette or mockup style.

---

## 7. Configuration (`.env`)

Copy `.env.example` to `.env` and adjust:

```powershell
Copy-Item .env.example .env
```

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs Flask sessions. Set a long random value in production. If omitted, a key is generated in `instance/secret_key` for SQLite; PostgreSQL requires this variable. |
| `DATABASE_URL` | Optional PostgreSQL connection URL. When set, the app uses PostgreSQL instead of the local SQLite database. |
| `ADMIN_EMAIL` | Admin email used **only when the admin account is first created**. |
| `ADMIN_PASSWORD` | Admin password used **only when the admin account is first created**. |
| `CONTACT_EMAIL` | Displayed email address |
| `CONTACT_PHONE_DISPLAY` | Human-readable phone display |
| `CONTACT_PHONE_TEL` | `tel:` link value |
| `WHATSAPP_NUMBER` | International number without `+` or spaces, e.g. `254727303107` |
| `SESSION_COOKIE_SECURE` | Set to `1` when serving over HTTPS |
| `HOST` / `PORT` | Development server binding |
| `FLASK_DEBUG` | `1` for debug mode. Keep `0` in production. |

Changing `ADMIN_EMAIL` or `ADMIN_PASSWORD` after the database has already been created does **not** change the existing account. Use **Admin → Settings → Change password**, or reset the database.

---

## 8. API reference

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/projects` | Public | List active projects, including any `demo_url`. Supports `ids`, `q`, `category`, `sort`, `limit`. |
| `POST` | `/api/orders` | Public | Create an order request. Recalculates all prices server-side. |
| `POST` | `/api/requests` | Public | Create a custom project brief. |
| `POST` | `/api/admin/login` | Public | Admin sign-in. |
| `POST` | `/api/admin/logout` | Admin | Sign out. |
| `GET` | `/api/admin/me` | Admin | Current admin and CSRF token. |
| `GET` | `/api/admin/stats` | Admin | Dashboard totals. |
| `GET/POST` | `/api/admin/projects` | Admin | List all or create a project. Optional `demo_url` must be a secure `https://` URL. |
| `PUT/DELETE` | `/api/admin/projects/<id>` | Admin | Update or delete a project. |
| `GET` | `/api/admin/orders` | Admin | List orders. Optional `?status=`. |
| `PATCH` | `/api/admin/orders/<id>` | Admin | Update order status. |
| `GET` | `/api/admin/requests` | Admin | List custom briefs. |
| `PATCH` | `/api/admin/requests/<id>` | Admin | Update brief status. |
| `POST` | `/api/admin/password` | Admin | Change the admin password. |
| `GET` | `/health` | Public | Health check. |

Admin write requests require the `X-CSRF-Token` header. The admin frontend obtains this from `/api/admin/me` and stores it in memory.

### Example order request

```json
{
  "name": "Jane Wanjiku",
  "email": "jane@example.com",
  "phone": "0727303107",
  "company": "Green Acres Ltd",
  "notes": "I need this before the January term.",
  "consent": true,
  "website_url": "",
  "items": [1, 6]
}
```

`items` accepts project IDs or objects with an `id` field. The server ignores client-supplied prices entirely.

---

## 9. Deployment

This Flask application can run on any Python host. Use PostgreSQL on Vercel because Vercel Functions do not provide durable local file storage. The app continues to use SQLite for local development unless `DATABASE_URL` is set.

### Render (free trial)

The root `render.yaml` defines a free Python web service and a free PostgreSQL database in Frankfurt.

1. Push the latest `main` branch to GitHub.
2. In Render, choose **New → Blueprint**, connect `dsimiyu301-bot/Project-cart`, and deploy the Blueprint from `render.yaml`.
3. When prompted, enter the admin email and a strong, unique admin password. Render generates the Flask `SECRET_KEY`; the Blueprint connects the app to PostgreSQL.
4. After deployment, open the service's `onrender.com` URL, check `/health`, and test the storefront, order submission, and `/admin/login`.

This is a trial setup: the free web service sleeps after 15 minutes without traffic, and the free PostgreSQL database expires 30 days after creation. Upgrade the PostgreSQL database from the Render Dashboard before it expires to keep its data; upgrade the web service too if you want it to stay awake. Keep both resources in the same region. Free databases are limited to 1 GB.

### Vercel

1. Push the project to a Git provider supported by Vercel, then import that repository as a Vercel project. Keep the project root as the Root Directory; Vercel detects the Flask app in `app.py`.
2. Create a PostgreSQL database with a provider such as Neon or Supabase, and copy its pooled connection URL if the provider offers one. The URL must permit connections from Vercel.
3. In **Vercel → Project → Settings → Environment Variables**, add these values for Production (and Preview if needed):

   ```text
   DATABASE_URL=postgresql://...
   SECRET_KEY=<long-random-secret>
   ADMIN_EMAIL=<your-admin-email>
   ADMIN_PASSWORD=<strong-unique-password>
   SESSION_COOKIE_SECURE=1
   ```

   Also add `WHATSAPP_NUMBER` and any contact overrides you use. Keep production secrets out of Git and `.env`.
4. Deploy. On first startup, the app creates the PostgreSQL tables, seeds the demo catalog and creates the initial admin account. Visit `/admin/login` and replace the demo catalog with your own offers.
5. Check `/health`, then test browsing, checkout, order submission and admin sign-in. Orders and admin edits are stored in PostgreSQL and persist across deployments.

Set `DATABASE_URL`, `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` before the first request. The app intentionally fails to initialize PostgreSQL without a secret key or initial admin credentials.

To deploy from the project folder with the [Vercel CLI](https://vercel.com/docs/cli):

```powershell
npx vercel
```

After testing the preview, publish it to Production with:

```powershell
npx vercel --prod
```

The existing `instance/projectkart.sqlite3` file is not automatically copied to PostgreSQL. The PostgreSQL database starts with the seeded demo catalog; export/import existing admin edits, orders, or briefs separately before directing users to the new deployment.

### Linux / Render / Railway

```bash
pip install -r requirements.txt
gunicorn --workers 1 --bind 0.0.0.0:8000 wsgi:app
```

Set at least:

```env
SECRET_KEY=...
DATABASE_URL=...  # Optional; uses PostgreSQL instead of SQLite when set
ADMIN_EMAIL=...
ADMIN_PASSWORD=...
SESSION_COOKIE_SECURE=1
WHATSAPP_NUMBER=254727303107
```

### Windows Server

```powershell
pip install -r requirements.txt
waitress-serve --listen=0.0.0.0:8000 wsgi:app
```

### SQLite persistence

The default database is a file at `instance/projectkart.sqlite3`.

- On a VPS, make sure the `instance/` directory is on persistent storage and backed up.
- On platforms with ephemeral filesystems (for example a free Render service), the database resets on redeploy. Attach a persistent disk, or migrate the data layer to PostgreSQL before going live.
- Use **one** Gunicorn worker while using SQLite. Multiple workers writing to the same SQLite file can cause lock errors. For a busier site, use PostgreSQL.

### Production checklist

- [ ] Change the default admin password.
- [ ] Set a strong `SECRET_KEY`.
- [ ] Set `SESSION_COOKIE_SECURE=1` and serve over HTTPS.
- [ ] Keep `FLASK_DEBUG=0`.
- [ ] Back up the active database (SQLite file or managed PostgreSQL).
- [ ] Confirm `WHATSAPP_NUMBER` is correct.
- [ ] Test the complete cart → checkout → WhatsApp flow.
- [ ] Replace the demo project prices and descriptions with your real offers.
- [ ] Add a privacy note if you will collect client data at scale.

---

## 10. Security notes

This project is suitable as a real small-business site, but it is not a payment processor. Before taking money online, add a proper payment integration and review the following:

- Admin routes are session-protected and CSRF-protected.
- Passwords use Werkzeug’s salted hashes.
- Public order totals are recalculated from the database.
- Jinja autoescaping and DOM `textContent` are used to reduce XSS risk.
- Input lengths and formats are validated server-side.
- Login attempts are limited in memory (8 attempts per IP per 10 minutes). This resets when the process restarts; use a shared store such as Redis for multi-process deployments.
- The site sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and a Content Security Policy.
- The public forms use a honeypot field, but a public site should also use a proper rate limiter or CAPTCHA if spam becomes a problem.
- No card numbers or M-Pesa credentials are stored.

---

## 11. Troubleshooting

**`flask` is not recognised**  
Use `python -m flask --app app init-db` instead.

**PowerShell says “running scripts is disabled”**  
Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the same terminal, then activate the virtual environment again.

**Port 5000 is already in use**  
Set another port: `$env:PORT=5050; python app.py` (PowerShell), or `PORT=5050 python app.py` (macOS/Linux).

**I changed the admin password in `.env` but cannot log in**  
The environment values only apply when the admin account is first created. Use **Admin → Settings** to change it, or run `python -m flask --app app reset-db` and set the new values before restarting.

**The cart looks stale**  
The cart refreshes prices from `/api/projects` when opened. If the server is down, it shows the saved snapshot and warns you. Refresh the page before checkout.

**Images are broken**  
Use a path under `/static/...` or a full `https://` URL. The placeholder image is at `/static/img/project-placeholder.svg`.

**I want to remove the demo projects**  
Delete them in **Admin → Projects**, then add your own. To wipe everything, use `reset-db` and edit the seed data in `app.py`.

---

## 12. Credits

- Design, code and seed content: **Daniel Wanjala Simiyu**
- Built with Python, Flask, SQLite, vanilla JavaScript, HTML and CSS
- Project cover art is original SVG generated by `tools/generate_covers.py`
- No external CSS framework, icon CDN, font CDN or image service is required

If you use this as your own portfolio, replace the seeded package names, prices, descriptions and contact details with your real offers before sending clients to the site.
