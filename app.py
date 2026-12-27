from __future__ import annotations

import json
import math
import os
import re
import secrets
import sqlite3
from collections import defaultdict, deque
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import psycopg
from flask import (
    Flask,
    abort,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE_PATH = INSTANCE_DIR / "projectkart.sqlite3"
SCHEMA_PATH = BASE_DIR / "schema.sql"
POSTGRES_SCHEMA_PATH = BASE_DIR / "schema_postgres.sql"


class PostgresRow(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def postgres_row_factory(cursor):
    columns = [column.name for column in cursor.description]
    return lambda values: PostgresRow(zip(columns, values))


class PostgresConnection:
    is_postgres = True

    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql: str, parameters=()):
        return self.connection.execute(sql.replace("?", "%s"), parameters)

    def commit(self) -> None:
        self.connection.commit()

    def rollback(self) -> None:
        self.connection.rollback()

    def close(self) -> None:
        self.connection.close()


def get_database_url() -> str | None:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return None
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    if not url.startswith("postgresql://"):
        raise RuntimeError("DATABASE_URL must use the postgresql:// scheme.")
    return url


def load_env_file(path: Path) -> None:
    """Load a simple KEY=VALUE .env file without adding another dependency."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


load_env_file(BASE_DIR / ".env")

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

DEPOSIT_RATE = 0.30
MAX_CART_ITEMS = 10
ORDER_STATUSES = ("new", "contacted", "in_progress", "delivered", "cancelled")
REQUEST_STATUSES = ("new", "contacted", "closed")
BUDGETS = ("under-50k", "50k-100k", "over-100k")


def load_secret_key() -> str:
    """Use SECRET_KEY if set, otherwise keep a random key in instance/."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key

    if get_database_url():
        raise RuntimeError("SECRET_KEY must be set when DATABASE_URL is configured.")

    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    key_path = INSTANCE_DIR / "secret_key"
    if key_path.exists():
        stored = key_path.read_text(encoding="utf-8").strip()
        if stored:
            return stored

    key = secrets.token_hex(32)
    key_path.write_text(key, encoding="utf-8")
    return key


app = Flask(__name__, instance_path=str(INSTANCE_DIR))
app.config.update(
    SECRET_KEY=load_secret_key(),
    DATABASE=str(DATABASE_PATH),
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
    JSON_SORT_KEYS=False,
)

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------


def get_db() -> Any:
    if "db" not in g:
        database_url = get_database_url()
        if database_url:
            g.db = PostgresConnection(
                psycopg.connect(database_url, row_factory=postgres_row_factory)
            )
        else:
            g.db = sqlite3.connect(app.config["DATABASE"], timeout=10)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def category_rows() -> list[dict]:
    rows = get_db().execute(
        """
        SELECT c.*, COUNT(p.id) AS project_count
        FROM categories c
        LEFT JOIN projects p ON p.category_id = c.id AND p.active = 1
        GROUP BY c.id
        ORDER BY c.id
        """
    ).fetchall()
    return [dict(row) for row in rows]


def parse_json_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed if str(item).strip()]


def project_dict(row: Any) -> dict:
    project = dict(row)
    project["tech_list"] = parse_json_list(project.get("tech"))
    project["feature_list"] = parse_json_list(project.get("features"))
    project["deposit"] = deposit_for(project["price"])
    return project


def fetch_project(
    *, project_id: int | None = None, slug: str | None = None, include_inactive: bool = False
) -> dict | None:
    sql = """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug, c.icon AS category_icon
        FROM projects p
        JOIN categories c ON c.id = p.category_id
        WHERE 1 = 1
    """
    params: list[object] = []
    if project_id is not None:
        sql += " AND p.id = ?"
        params.append(project_id)
    if slug is not None:
        sql += " AND p.slug = ?"
        params.append(slug)
    if not include_inactive:
        sql += " AND p.active = 1"
    row = get_db().execute(sql, params).fetchone()
    return project_dict(row) if row else None


def query_projects(
    *,
    q: str = "",
    category: str = "",
    budget: str = "",
    max_days: int | None = None,
    sort: str = "featured",
    featured_only: bool = False,
    limit: int | None = None,
) -> list[dict]:
    sql = """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug, c.icon AS category_icon
        FROM projects p
        JOIN categories c ON c.id = p.category_id
        WHERE p.active = 1
    """
    params: list[object] = []

    if q:
        like = f"%{q}%"
        sql += " AND (p.title LIKE ? OR p.tagline LIKE ? OR p.description LIKE ? OR p.tech LIKE ?)"
        params.extend([like, like, like, like])

    if category:
        sql += " AND c.slug = ?"
        params.append(category)

    if budget == "under-50k":
        sql += " AND p.price < 50000"
    elif budget == "50k-100k":
        sql += " AND p.price >= 50000 AND p.price <= 100000"
    elif budget == "over-100k":
        sql += " AND p.price > 100000"

    if max_days:
        sql += " AND p.delivery_days <= ?"
        params.append(max_days)

    if featured_only:
        sql += " AND p.featured = 1"

    order_sql = {
        "price_asc": "p.price ASC, p.id ASC",
        "price_desc": "p.price DESC, p.id ASC",
        "days_asc": "p.delivery_days ASC, p.id ASC",
        "newest": "p.id DESC",
        "featured": "p.featured DESC, p.id ASC",
    }.get(sort, "p.featured DESC, p.id ASC")
    sql += f" ORDER BY {order_sql}"

    if limit:
        sql += " LIMIT ?"
        params.append(int(limit))

    rows = get_db().execute(sql, params).fetchall()
    return [project_dict(row) for row in rows]


def deposit_for(price: int) -> int:
    """Round the 30% reservation deposit up to a clean KSh 100."""
    return int(math.ceil((price * DEPOSIT_RATE) / 100.0) * 100)


def get_categories() -> list[dict]:
    return category_rows()


@app.context_processor
def inject_globals():
    return {
        "site": OWNER,
        "nav_categories": get_categories(),
        "current_year": datetime.now(timezone.utc).year,
        "deposit_rate_percent": int(DEPOSIT_RATE * 100),
    }


@app.template_filter("kes")
def kes(value) -> str:
    try:
        return f"KSh {int(value):,}"
    except (TypeError, ValueError):
        return "KSh 0"


@app.template_filter("short_date")
def short_date(value) -> str:
    if not value:
        return ""
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
        return parsed.strftime("%d %b %Y")
    except ValueError:
        return str(value)[:10]


# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SEED_CATEGORIES = [
    ("business-websites", "Business Websites", "briefcase", "Company profiles, service pages and lead-generation websites."),
    ("online-stores", "Online Stores", "cart", "Product catalogues, carts, checkout flows and order dashboards."),
    ("school-systems", "School Systems", "cap", "School management, results, fees and parent-facing portals."),
    ("booking", "Booking & Hospitality", "calendar", "Reservations for hotels, lodges, salons, clinics and restaurants."),
    ("finance", "Finance & SACCO", "chart", "Savings, loans, contributions and member record systems."),
    ("dashboards", "Dashboards & Portals", "grid", "Admin panels, customer portals and internal business tools."),
    ("landing-pages", "Landing Pages", "rocket", "Fast, focused pages for launches, events and campaigns."),
]

SEED_PROJECTS = [
    {
        "category": "business-websites",
        "slug": "corporate-business-website",
        "title": "Corporate Business Website",
        "tagline": "A credible six-page website that turns visitors into enquiries.",
        "description": (
            "A polished company website for a professional services business, consultancy, contractor or NGO. "
            "It gives your organisation a trustworthy online home and makes it easy for customers to call, "
            "email or message you on WhatsApp.\n\n"
            "The package includes a custom home page, about page, services, project gallery, testimonials and "
            "a contact page. I build it mobile-first, connect your domain, add search-friendly titles and "
            "descriptions, and hand over the full source code with a short training session.\n\n"
            "You only need to send your logo, text and photos. If you do not have copy yet, I can help you "
            "shape the pages during the kick-off call."
        ),
        "price": 35000,
        "old_price": None,
        "delivery_days": 10,
        "revisions": 2,
        "support_days": 30,
        "badge": "Popular",
        "image": "/static/img/projects/corporate-business-website.svg",
        "tech": ["HTML5", "CSS3", "JavaScript", "Python / Flask", "SQLite"],
        "features": [
            "Up to 6 custom-designed pages",
            "Mobile and tablet responsive layout",
            "Contact form that saves enquiries",
            "WhatsApp click-to-chat button",
            "Basic on-page SEO setup",
            "Google Maps location embed",
            "Deployment and domain setup help",
            "Full source code + handover",
        ],
        "featured": 1,
    },
    {
        "category": "business-websites",
        "slug": "restaurant-cafe-website",
        "title": "Restaurant & Café Website",
        "tagline": "A mouth-watering menu site with table enquiries and directions.",
        "description": (
            "A stylish website for a restaurant, café, lounge or catering business. Guests can browse your "
            "food and drinks menu, see opening hours, find directions and send a table or catering enquiry "
            "straight to your phone.\n\n"
            "I design around your best food photography, with a menu that is easy to update yourself. The "
            "site is lightweight enough to load quickly on mobile data and looks sharp on every screen.\n\n"
            "Ideal for a new restaurant that needs a professional online presence without paying for a "
            "complex ordering system yet."
        ),
        "price": 28000,
        "old_price": None,
        "delivery_days": 7,
        "revisions": 2,
        "support_days": 21,
        "badge": None,
        "image": "/static/img/projects/restaurant-cafe-website.svg",
        "tech": ["HTML5", "CSS3", "JavaScript", "Python / Flask"],
        "features": [
            "Custom home and story page",
            "Digital menu with categories and prices",
            "Table reservation / catering enquiry form",
            "Opening hours and location section",
            "Photo gallery",
            "Instagram and WhatsApp links",
            "Mobile-first, fast-loading design",
            "Admin guide for menu updates",
        ],
        "featured": 0,
    },
    {
        "category": "business-websites",
        "slug": "ngo-donation-website",
        "title": "NGO, Church & Donation Website",
        "tagline": "Tell your story, show your impact and receive giving enquiries.",
        "description": (
            "A warm, cause-driven website for a church, foundation, CBO or charity. It presents your mission, "
            "programmes, leadership and impact, and gives well-wishers clear ways to give or get involved.\n\n"
            "The donation section can be wired to your preferred payment option, including M-Pesa paybill or "
            "till details, bank transfer, or a card provider on request. Because payment APIs require your "
            "business credentials, the site ships with a clearly structured giving page and a guided setup "
            "note so we can connect the exact option you use.\n\n"
            "Event and volunteer sign-up forms are included, with submissions stored for easy follow-up."
        ),
        "price": 45000,
        "old_price": None,
        "delivery_days": 14,
        "revisions": 2,
        "support_days": 30,
        "badge": None,
        "image": "/static/img/projects/ngo-donation-website.svg",
        "tech": ["HTML5", "CSS3", "JavaScript", "Python / Flask", "SQLite", "M-Pesa ready"],
        "features": [
            "Mission, programmes and impact pages",
            "Donation information section",
            "M-Pesa / bank giving details panel",
            "Volunteer and event sign-up forms",
            "News and upcoming events section",
            "Gallery and partner logos",
            "Admin inbox for form submissions",
            "Deployment and training included",
        ],
        "featured": 0,
    },
    {
        "category": "online-stores",
        "slug": "jumia-style-online-store",
        "title": "Jumia-Style Online Store",
        "tagline": "A complete multi-category shop with cart, checkout and admin.",
        "description": (
            "A full online shop modelled on the shopping experience Kenyans already know: a bold home page, "
            "category navigation, product cards, search, a slide-out cart and a simple checkout. It is ideal "
            "for a retailer who is ready to sell beyond WhatsApp and social media.\n\n"
            "The admin dashboard lets you add products, update prices and stock, upload images, view orders "
            "and mark them as paid or delivered. The front end is built for mobile data, with lazy-loaded "
            "images and a checkout that asks only for what is needed.\n\n"
            "Payment can be connected to M-Pesa Daraja, Paystack or Flutterwave once you have an account. "
            "The demo checkout works as an order-request flow out of the box, so you can start collecting "
            "orders immediately while payment integration is arranged."
        ),
        "price": 85000,
        "old_price": None,
        "delivery_days": 21,
        "revisions": 3,
        "support_days": 45,
        "badge": "Best seller",
        "image": "/static/img/projects/jumia-style-online-store.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3", "M-Pesa ready"],
        "features": [
            "Multi-category product catalogue",
            "Search, filters and sort options",
            "Persistent shopping cart",
            "Guest checkout and order requests",
            "Admin product and stock management",
            "Order dashboard with statuses",
            "M-Pesa / card integration ready",
            "Responsive storefront + SEO basics",
        ],
        "featured": 1,
    },
    {
        "category": "online-stores",
        "slug": "grocery-delivery-store",
        "title": "Grocery Delivery Store",
        "tagline": "Neighbourhood grocery ordering with delivery slots and rider notes.",
        "description": (
            "An online grocery store for a mini-mart, greengrocer or neighbourhood delivery business. "
            "Customers browse by aisle, add items to a basket and choose a delivery slot at checkout.\n\n"
            "The back office supports unit sizes, stock counts, low-stock warnings, delivery zones and order "
            "statuses from received to out-for-delivery. A printable order slip is included for packing.\n\n"
            "This project is built for a business that already fulfils deliveries. It can launch with "
            "cash-on-delivery or M-Pesa instructions, then add automated payments later."
        ),
        "price": 95000,
        "old_price": None,
        "delivery_days": 25,
        "revisions": 2,
        "support_days": 45,
        "badge": None,
        "image": "/static/img/projects/grocery-delivery-store.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Aisle and category browsing",
            "Basket with quantity controls",
            "Delivery-slot selection",
            "Delivery-zone and fee settings",
            "Stock counts and low-stock alerts",
            "Packing slip / order print view",
            "Order status workflow",
            "Admin training and handover",
        ],
        "featured": 0,
    },
    {
        "category": "school-systems",
        "slug": "school-management-system",
        "title": "School Management System",
        "tagline": "Students, classes, fees, exams and reports in one staff dashboard.",
        "description": (
            "A complete school administration system for a private school, academy or college. Office staff "
            "can register students, manage classes and streams, record fee payments, capture exam marks and "
            "print or export report cards.\n\n"
            "Teachers get a focused mark-entry view, while the administrator controls users, classes and "
            "academic terms. Parent-facing summaries can be added so guardians can check fees and results "
            "from a phone.\n\n"
            "This is a larger build, so we start with a requirements workshop and agree on the modules that "
            "matter most for your first term. The package includes data import templates for your existing "
            "student list."
        ),
        "price": 120000,
        "old_price": 140000,
        "delivery_days": 35,
        "revisions": 3,
        "support_days": 60,
        "badge": "Complete system",
        "image": "/static/img/projects/school-management-system.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3", "Chart.js ready"],
        "features": [
            "Student admission and profiles",
            "Classes, streams and academic terms",
            "Fee invoicing and payment records",
            "Exam entry and grading scales",
            "Printable / exportable report cards",
            "Staff accounts and permissions",
            "Dashboard with key school totals",
            "Student import template + training",
        ],
        "featured": 1,
    },
    {
        "category": "school-systems",
        "slug": "exam-results-portal",
        "title": "Exam Results Portal",
        "tagline": "Let students check results securely with an index number.",
        "description": (
            "A simple, secure results-checking portal for a school or college. Students enter an index number "
            "and a private PIN to view their results, subject grades and teacher comments.\n\n"
            "Administrators upload results from a spreadsheet or enter them manually, publish a sitting, and "
            "download a summary. Results stay hidden until you publish them, and every lookup can be logged.\n\n"
            "The portal is intentionally lean: no student accounts to manage, no app to install, and it "
            "works well on a basic smartphone."
        ),
        "price": 55000,
        "old_price": None,
        "delivery_days": 14,
        "revisions": 2,
        "support_days": 30,
        "badge": None,
        "image": "/static/img/projects/exam-results-portal.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Index-number + PIN result lookup",
            "Publish / unpublish exam sittings",
            "Bulk results import from Excel",
            "Subject grades and overall position",
            "Printable result slip",
            "Lookup log for the admin",
            "School branding and grading keys",
            "Hosting and handover support",
        ],
        "featured": 0,
    },
    {
        "category": "booking",
        "slug": "hotel-booking-website",
        "title": "Hotel & Lodge Booking Website",
        "tagline": "Showcase rooms and take direct booking enquiries without commission.",
        "description": (
            "A hospitality website for a hotel, lodge, guest house or Airbnb host. Guests explore rooms with "
            "photos, amenities and nightly rates, check availability and send a booking request directly to "
            "your reception.\n\n"
            "The admin area manages room types, rates, photo galleries and booking requests. You can confirm "
            "a booking by phone or WhatsApp and mark it in the dashboard. Optional M-Pesa deposit collection "
            "can be added when you are ready.\n\n"
            "The design leans on large photography and a calm, premium layout that helps justify your room "
            "rates and reduces reliance on booking platforms."
        ),
        "price": 75000,
        "old_price": None,
        "delivery_days": 21,
        "revisions": 2,
        "support_days": 45,
        "badge": "Popular",
        "image": "/static/img/projects/hotel-booking-website.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Room types, rates and amenities",
            "Availability-aware booking form",
            "Photo gallery and virtual tour section",
            "Booking dashboard for reception",
            "Email / WhatsApp confirmation links",
            "Seasonal rate notes",
            "M-Pesa deposit integration ready",
            "Mobile-first guest experience",
        ],
        "featured": 1,
    },
    {
        "category": "booking",
        "slug": "salon-spa-booking-system",
        "title": "Salon & Spa Booking System",
        "tagline": "Appointments, stylists and service menus without the phone tag.",
        "description": (
            "A booking system for a salon, barbershop, spa or wellness studio. Clients choose a service, "
            "stylist and time slot, then receive a clear confirmation request. Double bookings are blocked "
            "automatically.\n\n"
            "The team sees the day's appointments on a simple calendar and can mark clients as arrived, "
            "completed or no-show. Services, prices, duration and staff availability are all manageable from "
            "the admin area.\n\n"
            "Optional SMS or WhatsApp reminders can be connected later using a provider such as Africa's "
            "Talking; the core system works without any paid messaging service."
        ),
        "price": 48000,
        "old_price": None,
        "delivery_days": 14,
        "revisions": 2,
        "support_days": 30,
        "badge": None,
        "image": "/static/img/projects/salon-spa-booking-system.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Service menu with prices and duration",
            "Stylist / therapist selection",
            "Time-slot availability and clash checks",
            "Daily appointment calendar",
            "Client records and visit history",
            "No-show and completion statuses",
            "Deposit instructions on booking",
            "Staff training and handover",
        ],
        "featured": 0,
    },
    {
        "category": "finance",
        "slug": "sacco-management-dashboard",
        "title": "SACCO Management Dashboard",
        "tagline": "Members, savings, loans and repayments in a controlled back office.",
        "description": (
            "A serious back-office system for a SACCO, microfinance or credit group. Manage member records, "
            "savings deposits, share capital, loan applications, approvals, disbursements and repayment "
            "schedules from one dashboard.\n\n"
            "Role-based access separates tellers, loan officers and administrators. Every financial action "
            "is recorded in an audit trail, and statements can be printed or exported for members and "
            "committee reporting.\n\n"
            "We begin with a process-mapping session so the system matches your actual loan products and "
            "ledger rules, rather than forcing your team into a generic template."
        ),
        "price": 140000,
        "old_price": None,
        "delivery_days": 45,
        "revisions": 3,
        "support_days": 60,
        "badge": "Enterprise",
        "image": "/static/img/projects/sacco-management-dashboard.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Member onboarding and KYC fields",
            "Savings and share-capital ledger",
            "Loan application and approval flow",
            "Repayment schedules and balances",
            "Role-based staff permissions",
            "Printable member statements",
            "Audit trail for transactions",
            "Committee reports and exports",
        ],
        "featured": 1,
    },
    {
        "category": "finance",
        "slug": "chama-savings-tracker",
        "title": "Chama & Group Savings Tracker",
        "tagline": "A transparent record of contributions, fines and merry-go-round turns.",
        "description": (
            "A lightweight record system for a chama, welfare group or investment club. The treasurer records "
            "member contributions, fines, withdrawals and payouts, while members get a clear statement of "
            "where they stand.\n\n"
            "The dashboard highlights expected versus received contributions for the month and keeps a "
            "history that does not disappear when a WhatsApp group gets too busy. Reports can be exported "
            "for the AGM.\n\n"
            "It is deliberately simpler and more affordable than a full SACCO system, and can grow into one "
            "as your group formalises."
        ),
        "price": 60000,
        "old_price": None,
        "delivery_days": 18,
        "revisions": 2,
        "support_days": 30,
        "badge": None,
        "image": "/static/img/projects/chama-savings-tracker.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Member register and joining dates",
            "Monthly contribution tracking",
            "Fines and other adjustments",
            "Merry-go-round / payout schedule",
            "Member statement view",
            "Treasurer dashboard and totals",
            "CSV export for meetings",
            "Simple permissions and backup guide",
        ],
        "featured": 0,
    },
    {
        "category": "dashboards",
        "slug": "client-portal-admin-dashboard",
        "title": "Client Portal & Admin Dashboard",
        "tagline": "Give clients a login and your team a single source of truth.",
        "description": (
            "A secure portal for a service business that needs to share updates, documents, invoices or "
            "project progress with clients. Clients log in to see their own records, while staff manage "
            "everything from an internal dashboard.\n\n"
            "Typical uses include an agency project portal, a logistics tracking portal, a membership area or "
            "a supplier document hub. Access is scoped per client so nobody sees another customer's data.\n\n"
            "This package includes authentication, password reset guidance, role-based views, notifications "
            "and a clean admin interface. We tailor the data fields to your workflow."
        ),
        "price": 65000,
        "old_price": None,
        "delivery_days": 16,
        "revisions": 2,
        "support_days": 30,
        "badge": "New",
        "image": "/static/img/projects/client-portal-admin-dashboard.svg",
        "tech": ["Python / Flask", "SQLite", "JavaScript", "HTML5", "CSS3"],
        "features": [
            "Client registration and login",
            "Per-client private data views",
            "Staff admin dashboard",
            "Document / file link sharing",
            "Status updates and notifications",
            "Searchable client records",
            "Role-based access control",
            "Deployment and admin training",
        ],
        "featured": 0,
    },
    {
        "category": "landing-pages",
        "slug": "developer-portfolio-website",
        "title": "Developer Portfolio Website",
        "tagline": "A personal site that makes recruiters and clients take you seriously.",
        "description": (
            "A polished personal portfolio for a developer, designer or freelancer. It presents your "
            "bio, skills, selected work, services and contact details in a layout that is fast and easy to "
            "update.\n\n"
            "This exact ProjectKart design can be adapted into a plain portfolio without the storefront, or "
            "built with a project case-study section, downloadable CV and contact form. You get clean "
            "semantic HTML, responsive styling and a small Python backend for enquiries.\n\n"
            "It is a five-day build once your content and images are ready, and it is the most affordable "
            "way to start looking professional online."
        ),
        "price": 25000,
        "old_price": None,
        "delivery_days": 5,
        "revisions": 2,
        "support_days": 21,
        "badge": "Fast delivery",
        "image": "/static/img/projects/developer-portfolio-website.svg",
        "tech": ["HTML5", "CSS3", "JavaScript", "Python / Flask"],
        "features": [
            "Custom hero and personal brand",
            "About, skills and services sections",
            "Project case-study cards",
            "Downloadable CV button",
            "Contact form with admin inbox",
            "GitHub and social links",
            "SEO and Open Graph tags",
            "One-page or multi-page layout",
        ],
        "featured": 1,
    },
    {
        "category": "landing-pages",
        "slug": "event-conference-landing-page",
        "title": "Event & Conference Landing Page",
        "tagline": "One focused page to sell tickets and fill seats before the date.",
        "description": (
            "A high-conversion landing page for a conference, workshop, launch or church event. It presents "
            "the agenda, speakers, venue, ticket tiers and a clear registration form, with no distracting "
            "navigation.\n\n"
            "The page is designed to load quickly on mobile, since most guests will arrive from a WhatsApp "
            "or Instagram link. Registrations are stored in a dashboard and can be exported to Excel.\n\n"
            "Delivery is three days once the event content is supplied. A custom domain and a printable "
            "flyer QR code can be included on request."
        ),
        "price": 18000,
        "old_price": None,
        "delivery_days": 3,
        "revisions": 1,
        "support_days": 14,
        "badge": "Quick win",
        "image": "/static/img/projects/event-conference-landing-page.svg",
        "tech": ["HTML5", "CSS3", "JavaScript", "Python / Flask"],
        "features": [
            "Single-page conversion layout",
            "Event schedule and speaker cards",
            "Ticket tiers and pricing section",
            "Registration form + CSV export",
            "Countdown and venue details",
            "WhatsApp share button",
            "Open Graph preview for socials",
            "Fast mobile-first performance",
        ],
        "featured": 0,
    },
]


def seed_database(db) -> None:
    for slug, name, icon, description in SEED_CATEGORIES:
        db.execute(
            """
            INSERT INTO categories (slug, name, icon, description)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (slug) DO NOTHING
            """,
            (slug, name, icon, description),
        )

    existing_projects = db.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    if existing_projects == 0:
        category_ids = {
            row["slug"]: row["id"]
            for row in db.execute("SELECT id, slug FROM categories").fetchall()
        }
        for item in SEED_PROJECTS:
            db.execute(
                """
                INSERT INTO projects (
                    category_id, slug, title, tagline, description, price, old_price,
                    delivery_days, revisions, support_days, badge, image, tech, features,
                    featured, active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT (slug) DO NOTHING
                """,
                (
                    category_ids[item["category"]],
                    item["slug"],
                    item["title"],
                    item["tagline"],
                    item["description"],
                    item["price"],
                    item["old_price"],
                    item["delivery_days"],
                    item["revisions"],
                    item["support_days"],
                    item["badge"],
                    item["image"],
                    json.dumps(item["tech"]),
                    json.dumps(item["features"]),
                    item["featured"],
                ),
            )

    admin_email = os.environ.get("ADMIN_EMAIL", "admin@projectkart.co.ke").strip().lower()
    existing_admin = db.execute("SELECT COUNT(*) FROM admin_users").fetchone()[0]
    if existing_admin == 0:
        if getattr(db, "is_postgres", False) and (
            not os.environ.get("ADMIN_EMAIL") or not os.environ.get("ADMIN_PASSWORD")
        ):
            raise RuntimeError(
                "ADMIN_EMAIL and ADMIN_PASSWORD must be set before initializing PostgreSQL."
            )
        admin_password = os.environ.get("ADMIN_PASSWORD", "Admin@1234")
        db.execute(
            """
            INSERT INTO admin_users (name, email, password_hash)
            VALUES (?, ?, ?)
            ON CONFLICT (email) DO NOTHING
            """,
            ("Daniel Simiyu", admin_email, generate_password_hash(admin_password)),
        )


def init_database(reset: bool = False) -> None:
    database_url = get_database_url()
    if database_url:
        db = PostgresConnection(
            psycopg.connect(database_url, row_factory=postgres_row_factory)
        )
    else:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(app.config["DATABASE"])
        db.row_factory = sqlite3.Row
    try:
        if reset:
            for table in ("orders", "requests", "projects", "admin_users", "categories"):
                db.execute(f"DROP TABLE IF EXISTS {table}")
        schema_path = POSTGRES_SCHEMA_PATH if database_url else SCHEMA_PATH
        schema = schema_path.read_text(encoding="utf-8")
        if database_url:
            for statement in schema.split(";"):
                if statement.strip():
                    db.execute(statement)
        else:
            db.executescript(schema)
            project_columns = {
                row["name"] for row in db.execute("PRAGMA table_info(projects)").fetchall()
            }
            if "demo_url" not in project_columns:
                db.execute("ALTER TABLE projects ADD COLUMN demo_url TEXT NOT NULL DEFAULT ''")
        seed_database(db)
        db.commit()
    finally:
        db.close()


@app.cli.command("init-db")
def init_db_command():
    """Create/seed the database without deleting existing records."""
    init_database(reset=False)
    print(f"Database ready at {app.config['DATABASE']}")


@app.cli.command("reset-db")
def reset_db_command():
    """DANGER: drop all tables and reseed the demo database."""
    init_database(reset=True)
    print("Database reset and reseeded.")


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def clean_text(value, max_length: int) -> str:
    if value is None:
        return ""
    return str(value).strip()[:max_length]


def valid_email(value: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", value or ""))


def normalise_phone(value: str) -> str | None:
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("254") and len(digits) == 12:
        normalised = "+" + digits
    elif digits.startswith("0") and len(digits) == 10:
        normalised = "+254" + digits[1:]
    elif len(digits) == 9 and digits[0] in "71":
        normalised = "+254" + digits
    else:
        return None
    if re.fullmatch(r"\+254(7|1)\d{8}", normalised):
        return normalised
    return None


def validation_error(message: str, status: int = 400):
    return jsonify({"ok": False, "error": message}), status


def cart_ids_from_payload(data: dict) -> list[int]:
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Your cart is empty. Add at least one project first.")
    if len(raw_items) > MAX_CART_ITEMS:
        raise ValueError(f"You can request up to {MAX_CART_ITEMS} projects at a time.")
    ids: list[int] = []
    for raw in raw_items:
        value = raw.get("id") if isinstance(raw, dict) else raw
        try:
            project_id = int(value)
        except (TypeError, ValueError):
            raise ValueError("One of the cart items is invalid.") from None
        if project_id not in ids:
            ids.append(project_id)
    return ids


def build_order_whatsapp(order: dict, items: list[dict]) -> str:
    item_lines = "\n".join(
        f"• {item['title']} — KSh {int(item['price']):,} ({int(item['delivery_days'])} days)"
        for item in items
    )
    message = (
        f"Hi Daniel, I'm {order['name']}. I just placed request {order['ref']} on ProjectKart.\n\n"
        f"{item_lines}\n\n"
        f"Subtotal: KSh {int(order['subtotal']):,}\n"
        f"30% deposit to start: KSh {int(order['deposit']):,}\n"
        f"Estimated build time: {int(order['timeline_days'])} days\n\n"
        f"Phone: {order['phone']}\n"
        f"Email: {order['email']}\n"
    )
    if order.get("company"):
        message += f"Business: {order['company']}\n"
    if order.get("notes"):
        message += f"\nNotes: {order['notes']}\n"
    message += "\nPlease confirm the scope and next steps."
    return f"https://wa.me/{OWNER['whatsapp']}?text={quote(message, safe='')}"


def order_payload(order_row: sqlite3.Row, items: list[dict]) -> dict:
    order = dict(order_row)
    order["items"] = items
    order["whatsapp_url"] = build_order_whatsapp(order, items)
    return order


# ---------------------------------------------------------------------------
# Storefront routes
# ---------------------------------------------------------------------------


@app.route("/")
def home():
    q = clean_text(request.args.get("q"), 100)
    category = clean_text(request.args.get("category"), 80)
    budget = clean_text(request.args.get("budget"), 20)
    sort = clean_text(request.args.get("sort"), 20) or "featured"
    max_days_raw = clean_text(request.args.get("max_days"), 5)

    if budget not in BUDGETS:
        budget = ""
    if sort not in {"featured", "price_asc", "price_desc", "days_asc", "newest"}:
        sort = "featured"
    try:
        max_days = int(max_days_raw) if max_days_raw else None
    except ValueError:
        max_days = None
    if max_days not in (7, 14, 30, None):
        max_days = None

    valid_category_slugs = {row["slug"] for row in category_rows()}
    if category not in valid_category_slugs:
        category = ""

    projects = query_projects(
        q=q, category=category, budget=budget, max_days=max_days, sort=sort
    )
    featured = query_projects(featured_only=True, limit=4)
    all_projects = get_db().execute(
        "SELECT COUNT(*) FROM projects WHERE active = 1"
    ).fetchone()[0]
    starting_price = get_db().execute(
        "SELECT MIN(price) FROM projects WHERE active = 1"
    ).fetchone()[0] or 0
    selected_category = next(
        (row for row in category_rows() if row["slug"] == category), None
    )
    event_package = fetch_project(slug="event-conference-landing-page")
    has_filters = bool(q or category or budget or max_days)

    return render_template(
        "home.html",
        projects=projects,
        featured=featured,
        categories=category_rows(),
        all_projects=all_projects,
        starting_price=starting_price,
        q=q,
        selected_category=selected_category,
        budget=budget,
        max_days=max_days,
        sort=sort,
        has_filters=has_filters,
        event_package=event_package,
    )


@app.route("/project/<slug>")
def project_detail(slug: str):
    project = fetch_project(slug=slug)
    if not project:
        abort(404)
    related = [
        item
        for item in query_projects(category=project["category_slug"], limit=4)
        if item["id"] != project["id"]
    ][:3]
    ask_message = (
        f"Hi Daniel, I'm interested in the {project['title']} package "
        f"({project['price']:,} KES, {project['delivery_days']} days) on ProjectKart. "
        "Please tell me more."
    )
    whatsapp_ask = f"https://wa.me/{OWNER['whatsapp']}?text={quote(ask_message, safe='')}"
    return render_template(
        "project.html",
        project=project,
        related=related,
        whatsapp_ask=whatsapp_ask,
    )


@app.route("/cart")
def cart_page():
    return render_template("cart.html")


@app.route("/checkout")
def checkout_page():
    return render_template("checkout.html")


@app.route("/custom")
def custom_page():
    return render_template("custom.html")


@app.route("/success/<ref>")
def success_page(ref: str):
    row = get_db().execute("SELECT * FROM orders WHERE ref = ?", (ref,)).fetchone()
    if not row:
        abort(404)
    items = json.loads(row["items_json"]) if row["items_json"] else []
    order = order_payload(row, items)
    return render_template("success.html", order=order)


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "ProjectKart", "status": "healthy"})


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


@app.get("/api/projects")
def api_projects():
    ids_raw = clean_text(request.args.get("ids"), 300)
    if ids_raw:
        ids: list[int] = []
        for chunk in ids_raw.split(","):
            try:
                value = int(chunk)
            except ValueError:
                continue
            if value not in ids:
                ids.append(value)
        ids = ids[:MAX_CART_ITEMS]
        if not ids:
            return jsonify({"ok": True, "projects": [], "count": 0})
        placeholders = ",".join("?" for _ in ids)
        rows = get_db().execute(
            f"""
            SELECT p.*, c.name AS category_name, c.slug AS category_slug,
                   c.icon AS category_icon
            FROM projects p JOIN categories c ON c.id = p.category_id
            WHERE p.active = 1 AND p.id IN ({placeholders})
            """,
            ids,
        ).fetchall()
        by_id = {row["id"]: project_dict(row) for row in rows}
        projects = [by_id[project_id] for project_id in ids if project_id in by_id]
        return jsonify({"ok": True, "projects": projects, "count": len(projects)})

    q = clean_text(request.args.get("q"), 100)
    category = clean_text(request.args.get("category"), 80)
    sort = clean_text(request.args.get("sort"), 20) or "featured"
    try:
        limit = min(int(request.args.get("limit", 50)), 100)
    except ValueError:
        limit = 50
    projects = query_projects(q=q, category=category, sort=sort, limit=limit)
    return jsonify({"ok": True, "projects": projects, "count": len(projects)})


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    if clean_text(data.get("website_url"), 200):
        return validation_error("Could not submit the form. Please try again.")

    name = clean_text(data.get("name"), 80)
    email = clean_text(data.get("email"), 120).lower()
    phone_raw = clean_text(data.get("phone"), 30)
    company = clean_text(data.get("company"), 120)
    notes = clean_text(data.get("notes"), 2000)

    if len(name) < 2:
        return validation_error("Please enter your full name.")
    if not valid_email(email):
        return validation_error("Please enter a valid email address.")
    phone = normalise_phone(phone_raw)
    if not phone:
        return validation_error("Enter a valid Kenyan phone number, e.g. 0727 303 107.")
    if data.get("consent") is not True:
        return validation_error("Please accept the scope-confirmation note before ordering.")

    try:
        ids = cart_ids_from_payload(data)
    except ValueError as exc:
        return validation_error(str(exc))

    placeholders = ",".join("?" for _ in ids)
    rows = get_db().execute(
        f"""
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM projects p JOIN categories c ON c.id = p.category_id
        WHERE p.active = 1 AND p.id IN ({placeholders})
        """,
        ids,
    ).fetchall()
    by_id = {row["id"]: row for row in rows}
    if len(by_id) != len(ids):
        return validation_error(
            "One of the projects in your cart is no longer available. Refresh your cart and try again.",
            409,
        )

    selected = [by_id[project_id] for project_id in ids]
    items = [
        {
            "id": row["id"],
            "slug": row["slug"],
            "title": row["title"],
            "price": int(row["price"]),
            "delivery_days": int(row["delivery_days"]),
            "image": row["image"],
            "category": row["category_name"],
        }
        for row in selected
    ]
    subtotal = sum(item["price"] for item in items)
    timeline_days = sum(item["delivery_days"] for item in items)
    deposit = deposit_for(subtotal)

    db = get_db()
    ref = ""
    for _ in range(10):
        candidate = f"PK-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(4).upper()}"
        exists = db.execute("SELECT 1 FROM orders WHERE ref = ?", (candidate,)).fetchone()
        if not exists:
            ref = candidate
            break
    if not ref:
        return validation_error("Could not create an order reference. Please try again.", 500)

    db.execute(
        """
        INSERT INTO orders
            (ref, name, email, phone, company, notes, items_json, subtotal, deposit,
             timeline_days, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new')
        """,
        (
            ref,
            name,
            email,
            phone,
            company,
            notes,
            json.dumps(items),
            subtotal,
            deposit,
            timeline_days,
        ),
    )
    db.commit()

    row = db.execute("SELECT * FROM orders WHERE ref = ?", (ref,)).fetchone()
    order = order_payload(row, items)
    return jsonify({"ok": True, "order": order, "whatsapp_url": order["whatsapp_url"]}), 201


@app.post("/api/requests")
def create_request():
    data = request.get_json(silent=True) or {}
    if clean_text(data.get("website_url"), 200):
        return validation_error("Could not submit the form. Please try again.")

    name = clean_text(data.get("name"), 80)
    email = clean_text(data.get("email"), 120).lower()
    phone_raw = clean_text(data.get("phone"), 30)
    project_type = clean_text(data.get("project_type"), 80)
    budget = clean_text(data.get("budget"), 60)
    timeline = clean_text(data.get("timeline"), 60)
    details = clean_text(data.get("details"), 3000)

    if len(name) < 2:
        return validation_error("Please enter your full name.")
    if not valid_email(email):
        return validation_error("Please enter a valid email address.")
    phone = normalise_phone(phone_raw)
    if not phone:
        return validation_error("Enter a valid Kenyan phone number, e.g. 0727 303 107.")
    if len(details) < 20:
        return validation_error("Tell me a little more about the project (at least 20 characters).")
    if data.get("consent") is not True:
        return validation_error("Please accept the contact note before sending your brief.")

    db = get_db()
    ref = ""
    for _ in range(10):
        candidate = f"REQ-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(4).upper()}"
        if not db.execute("SELECT 1 FROM requests WHERE ref = ?", (candidate,)).fetchone():
            ref = candidate
            break
    if not ref:
        return validation_error("Could not create a request reference. Please try again.", 500)

    db.execute(
        """
        INSERT INTO requests
            (ref, name, email, phone, project_type, budget, timeline, details, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new')
        """,
        (ref, name, email, phone, project_type, budget, timeline, details),
    )
    db.commit()

    message = (
        f"Hi Daniel, I'm {name}. I sent a custom project brief on ProjectKart ({ref}).\n\n"
        f"Project type: {project_type or 'Not specified'}\n"
        f"Budget: {budget or 'Not specified'}\n"
        f"Preferred timeline: {timeline or 'Not specified'}\n\n"
        f"{details}\n\n"
        f"Phone: {phone}\nEmail: {email}"
    )
    whatsapp_url = f"https://wa.me/{OWNER['whatsapp']}?text={quote(message, safe='')}"
    return jsonify({"ok": True, "ref": ref, "whatsapp_url": whatsapp_url}), 201


# ---------------------------------------------------------------------------
# Admin authentication
# ---------------------------------------------------------------------------

login_attempts: dict[str, deque] = defaultdict(deque)


def csrf_token() -> str:
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf"] = token
    return token


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return jsonify({"ok": False, "error": "Please sign in to the admin area."}), 401
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            supplied = request.headers.get("X-CSRF-Token", "")
            expected = session.get("_csrf", "")
            if not supplied or not expected or not secrets.compare_digest(supplied, expected):
                return (
                    jsonify(
                        {
                            "ok": False,
                            "error": "Security token expired. Refresh the page and try again.",
                        }
                    ),
                    403,
                )
        return view(*args, **kwargs)

    return wrapped


@app.get("/admin/login")
def admin_login_page():
    if session.get("admin_id"):
        return redirect(url_for("admin_page"))
    return render_template("admin_login.html")


@app.get("/admin")
def admin_page():
    if not session.get("admin_id"):
        return redirect(url_for("admin_login_page"))
    return render_template("admin.html", csrf_token=csrf_token())


@app.post("/api/admin/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    email = clean_text(data.get("email"), 120).lower()
    password = str(data.get("password") or "")
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()

    now = datetime.now(timezone.utc)
    attempts = login_attempts[client_ip]
    while attempts and (now - attempts[0]).total_seconds() > 600:
        attempts.popleft()
    if len(attempts) >= 8:
        return validation_error("Too many sign-in attempts. Wait 10 minutes and try again.", 429)

    if not valid_email(email) or not password:
        return validation_error("Enter your admin email and password.")

    user = get_db().execute(
        "SELECT * FROM admin_users WHERE email = ?", (email,)
    ).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        attempts.append(now)
        return validation_error("The email or password is incorrect.", 401)

    attempts.clear()
    session.clear()
    session["admin_id"] = user["id"]
    session["admin_email"] = user["email"]
    session["admin_name"] = user["name"]
    token = csrf_token()
    return jsonify(
        {
            "ok": True,
            "admin": {"name": user["name"], "email": user["email"]},
            "csrf_token": token,
            "redirect": url_for("admin_page"),
        }
    )


@app.post("/api/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/admin/me")
@admin_required
def admin_me():
    return jsonify(
        {
            "ok": True,
            "admin": {
                "name": session.get("admin_name"),
                "email": session.get("admin_email"),
            },
            "csrf_token": csrf_token(),
        }
    )


# ---------------------------------------------------------------------------
# Admin API
# ---------------------------------------------------------------------------


def admin_stats() -> dict:
    db = get_db()
    project_total = db.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    active_projects = db.execute(
        "SELECT COUNT(*) FROM projects WHERE active = 1"
    ).fetchone()[0]
    order_total = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    new_orders = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = 'new'"
    ).fetchone()[0]
    request_total = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    new_requests = db.execute(
        "SELECT COUNT(*) FROM requests WHERE status = 'new'"
    ).fetchone()[0]
    pipeline = db.execute(
        "SELECT COALESCE(SUM(subtotal), 0) FROM orders WHERE status IN ('new', 'contacted', 'in_progress')"
    ).fetchone()[0]
    recent_orders = db.execute(
        "SELECT ref, name, subtotal, status, created_at FROM orders ORDER BY id DESC LIMIT 5"
    ).fetchall()
    return {
        "projects": project_total,
        "active_projects": active_projects,
        "orders": order_total,
        "new_orders": new_orders,
        "requests": request_total,
        "new_requests": new_requests,
        "pipeline": int(pipeline),
        "recent_orders": [dict(row) for row in recent_orders],
    }


def normalise_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80].strip("-")


def payload_list(value, *, split_commas: bool = False) -> list[str]:
    if isinstance(value, list):
        raw = value
    elif isinstance(value, str):
        separator = r"[\n,]+" if split_commas else r"\n+"
        raw = re.split(separator, value)
    else:
        raw = []
    cleaned: list[str] = []
    for item in raw:
        text = clean_text(item, 220)
        if text and text not in cleaned:
            cleaned.append(text)
    return cleaned[:12]


def parse_project_payload(data: dict) -> dict:
    title = clean_text(data.get("title"), 120)
    if len(title) < 3:
        raise ValueError("Project title must be at least 3 characters.")

    slug_source = clean_text(data.get("slug"), 80) or title
    slug = normalise_slug(slug_source)
    if len(slug) < 3:
        raise ValueError("Project slug must contain letters or numbers.")

    category_slug = clean_text(data.get("category_slug"), 80)
    category = get_db().execute(
        "SELECT id FROM categories WHERE slug = ?", (category_slug,)
    ).fetchone()
    if not category:
        raise ValueError("Choose a valid category.")

    tagline = clean_text(data.get("tagline"), 180)
    if len(tagline) < 10:
        raise ValueError("Add a short tagline of at least 10 characters.")

    description = clean_text(data.get("description"), 6000)
    if len(description) < 30:
        raise ValueError("Add a description of at least 30 characters.")

    try:
        price = int(data.get("price"))
    except (TypeError, ValueError):
        raise ValueError("Price must be a whole number in Kenyan shillings.") from None
    if price < 1000 or price > 10_000_000:
        raise ValueError("Price must be between KSh 1,000 and KSh 10,000,000.")

    old_price_raw = data.get("old_price")
    old_price = None
    if old_price_raw not in (None, ""):
        try:
            old_price = int(old_price_raw)
        except (TypeError, ValueError):
            raise ValueError("Old price must be a whole number.") from None
        if old_price <= price:
            old_price = None
        if old_price and old_price > 20_000_000:
            raise ValueError("Old price is too large.")

    try:
        delivery_days = int(data.get("delivery_days"))
    except (TypeError, ValueError):
        raise ValueError("Delivery days must be a whole number.") from None
    if not 1 <= delivery_days <= 365:
        raise ValueError("Delivery days must be between 1 and 365.")

    try:
        revisions = int(data.get("revisions", 2))
        support_days = int(data.get("support_days", 30))
    except (TypeError, ValueError):
        raise ValueError("Revisions and support days must be whole numbers.") from None
    if not 0 <= revisions <= 20:
        raise ValueError("Revisions must be between 0 and 20.")
    if not 0 <= support_days <= 365:
        raise ValueError("Support days must be between 0 and 365.")

    image = clean_text(data.get("image"), 500)
    if not image:
        image = "/static/img/project-placeholder.svg"
    if not (image.startswith("/static/") or image.startswith("https://")):
        raise ValueError("Image must be a local /static/ path or a full https:// URL.")

    demo_url = clean_text(data.get("demo_url"), 2000)
    if demo_url:
        try:
            parsed_demo_url = urlsplit(demo_url)
            valid_demo_url = (
                parsed_demo_url.scheme.lower() == "https"
                and bool(parsed_demo_url.hostname)
                and parsed_demo_url.username is None
                and parsed_demo_url.password is None
                and not re.search(r"\s", demo_url)
            )
            parsed_demo_url.port
        except ValueError:
            valid_demo_url = False
        if not valid_demo_url:
            raise ValueError("Live project link must be a valid https:// URL.")

    tech = payload_list(data.get("tech"), split_commas=True)
    features = payload_list(data.get("features"))
    if not features:
        raise ValueError("Add at least one feature (one per line).")

    badge = clean_text(data.get("badge"), 40) or None
    return {
        "title": title,
        "slug": slug,
        "category_id": category["id"],
        "tagline": tagline,
        "description": description,
        "price": price,
        "old_price": old_price,
        "delivery_days": delivery_days,
        "revisions": revisions,
        "support_days": support_days,
        "badge": badge,
        "image": image,
        "demo_url": demo_url,
        "tech": json.dumps(tech),
        "features": json.dumps(features),
        "featured": 1 if data.get("featured") else 0,
        "active": 1 if data.get("active", True) else 0,
    }


@app.get("/api/admin/stats")
@admin_required
def api_admin_stats():
    return jsonify({"ok": True, "stats": admin_stats()})


@app.get("/api/admin/projects")
@admin_required
def api_admin_projects():
    rows = get_db().execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug,
               c.icon AS category_icon
        FROM projects p JOIN categories c ON c.id = p.category_id
        ORDER BY p.id DESC
        """
    ).fetchall()
    return jsonify({"ok": True, "projects": [project_dict(row) for row in rows]})


@app.post("/api/admin/projects")
@admin_required
def api_admin_create_project():
    data = request.get_json(silent=True) or {}
    try:
        values = parse_project_payload(data)
    except ValueError as exc:
        return validation_error(str(exc))
    db = get_db()
    if db.execute("SELECT 1 FROM projects WHERE slug = ?", (values["slug"],)).fetchone():
        return validation_error("A project with that slug already exists. Choose another slug.", 409)
    try:
        insert_sql = """
            INSERT INTO projects
                (category_id, slug, title, tagline, description, price, old_price,
                 delivery_days, revisions, support_days, badge, image, demo_url, tech,
                 features, featured, active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        if getattr(db, "is_postgres", False):
            insert_sql += " RETURNING id"
        cursor = db.execute(
            insert_sql,
            (
                values["category_id"],
                values["slug"],
                values["title"],
                values["tagline"],
                values["description"],
                values["price"],
                values["old_price"],
                values["delivery_days"],
                values["revisions"],
                values["support_days"],
                values["badge"],
                values["image"],
                values["demo_url"],
                values["tech"],
                values["features"],
                values["featured"],
                values["active"],
            ),
        )
        db.commit()
    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        db.rollback()
        return validation_error("Could not save the project. Check the slug and try again.", 409)
    project_id = (
        cursor.fetchone()["id"]
        if getattr(db, "is_postgres", False)
        else cursor.lastrowid
    )
    project = fetch_project(project_id=project_id, include_inactive=True)
    return jsonify({"ok": True, "project": project}), 201


@app.put("/api/admin/projects/<int:project_id>")
@admin_required
def api_admin_update_project(project_id: int):
    db = get_db()
    existing = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        return validation_error("Project not found.", 404)
    data = request.get_json(silent=True) or {}
    try:
        values = parse_project_payload(data)
    except ValueError as exc:
        return validation_error(str(exc))
    conflict = db.execute(
        "SELECT 1 FROM projects WHERE slug = ? AND id != ?", (values["slug"], project_id)
    ).fetchone()
    if conflict:
        return validation_error("Another project already uses that slug.", 409)
    try:
        db.execute(
            """
            UPDATE projects SET
                category_id = ?, slug = ?, title = ?, tagline = ?, description = ?,
                price = ?, old_price = ?, delivery_days = ?, revisions = ?,
                support_days = ?, badge = ?, image = ?, demo_url = ?, tech = ?, features = ?,
                featured = ?, active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                values["category_id"],
                values["slug"],
                values["title"],
                values["tagline"],
                values["description"],
                values["price"],
                values["old_price"],
                values["delivery_days"],
                values["revisions"],
                values["support_days"],
                values["badge"],
                values["image"],
                values["demo_url"],
                values["tech"],
                values["features"],
                values["featured"],
                values["active"],
                project_id,
            ),
        )
        db.commit()
    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        db.rollback()
        return validation_error("Could not update the project. Check the slug and try again.", 409)
    project = fetch_project(project_id=project_id, include_inactive=True)
    return jsonify({"ok": True, "project": project})


@app.delete("/api/admin/projects/<int:project_id>")
@admin_required
def api_admin_delete_project(project_id: int):
    db = get_db()
    existing = db.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        return validation_error("Project not found.", 404)
    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    return jsonify({"ok": True, "deleted": project_id})


@app.get("/api/admin/orders")
@admin_required
def api_admin_orders():
    status = clean_text(request.args.get("status"), 20)
    sql = "SELECT * FROM orders"
    params: list[object] = []
    if status in ORDER_STATUSES:
        sql += " WHERE status = ?"
        params.append(status)
    sql += " ORDER BY id DESC"
    rows = get_db().execute(sql, params).fetchall()
    orders = []
    for row in rows:
        items = json.loads(row["items_json"]) if row["items_json"] else []
        order = dict(row)
        order["items"] = items
        order["whatsapp_url"] = build_order_whatsapp(order, items)
        orders.append(order)
    return jsonify({"ok": True, "orders": orders})


@app.patch("/api/admin/orders/<int:order_id>")
@admin_required
def api_admin_update_order(order_id: int):
    data = request.get_json(silent=True) or {}
    status = clean_text(data.get("status"), 20)
    if status not in ORDER_STATUSES:
        return validation_error("Choose a valid order status.")
    db = get_db()
    if not db.execute("SELECT 1 FROM orders WHERE id = ?", (order_id,)).fetchone():
        return validation_error("Order not found.", 404)
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    db.commit()
    return jsonify({"ok": True, "status": status})


@app.get("/api/admin/requests")
@admin_required
def api_admin_requests():
    rows = get_db().execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
    return jsonify({"ok": True, "requests": [dict(row) for row in rows]})


@app.patch("/api/admin/requests/<int:request_id>")
@admin_required
def api_admin_update_request(request_id: int):
    data = request.get_json(silent=True) or {}
    status = clean_text(data.get("status"), 20)
    if status not in REQUEST_STATUSES:
        return validation_error("Choose a valid request status.")
    db = get_db()
    if not db.execute("SELECT 1 FROM requests WHERE id = ?", (request_id,)).fetchone():
        return validation_error("Request not found.", 404)
    db.execute("UPDATE requests SET status = ? WHERE id = ?", (status, request_id))
    db.commit()
    return jsonify({"ok": True, "status": status})


@app.post("/api/admin/password")
@admin_required
def api_admin_password():
    data = request.get_json(silent=True) or {}
    current = str(data.get("current_password") or "")
    new_password = str(data.get("new_password") or "")
    if len(new_password) < 8:
        return validation_error("New password must be at least 8 characters.")
    if not re.search(r"[A-Za-z]", new_password) or not re.search(r"\d", new_password):
        return validation_error("Use at least one letter and one number in the new password.")
    db = get_db()
    user = db.execute(
        "SELECT * FROM admin_users WHERE id = ?", (session["admin_id"],)
    ).fetchone()
    if not user or not check_password_hash(user["password_hash"], current):
        return validation_error("Your current password is incorrect.", 401)
    db.execute(
        "UPDATE admin_users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_password), user["id"]),
    )
    db.commit()
    return jsonify({"ok": True, "message": "Password updated. Use the new password next time."})


# ---------------------------------------------------------------------------
# Errors and headers
# ---------------------------------------------------------------------------


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": "Not found."}), 404
    return render_template("404.html"), 404


@app.errorhandler(413)
def request_too_large(_error):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": "The request is too large."}), 413
    return render_template("404.html"), 413


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data: https:; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; "
        "connect-src 'self'; font-src 'self'; frame-ancestors 'self'; "
        "form-action 'self' https://wa.me; base-uri 'self'",
    )
    if request.path.startswith("/api/admin") or request.path.startswith("/admin"):
        response.headers["Cache-Control"] = "no-store"
    return response


# Initialise on import so `python app.py` and `flask run` both work.
init_database()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
