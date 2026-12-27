"""Generate the local SVG cover art used by the Websitestore demo.

Run from the project root:
    python tools/generate_covers.py

The output is committed to static/img/projects, so the site works offline.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "img" / "projects"
FONT = "Segoe UI, Arial, Helvetica, sans-serif"
MONO = "Consolas, Courier New, monospace"

PROJECTS = [
    {
        "slug": "corporate-business-website",
        "title": "Corporate Business Website",
        "category": "Business Websites",
        "kind": "website",
        "c1": "#112A3A", "c2": "#1F5C66", "accent": "#F2A65A",
        "brand": "NORTHSTAR",
        "headline": ["Building trust.", "Delivering results."],
        "sub": "Strategy, advisory and growth for ambitious businesses.",
        "cards": [("Strategy", "Clear direction"), ("Advisory", "Expert guidance"), ("Growth", "Measurable results")],
    },
    {
        "slug": "restaurant-cafe-website",
        "title": "Restaurant & Café Website",
        "category": "Business Websites",
        "kind": "website",
        "c1": "#321B18", "c2": "#8C3B1E", "accent": "#F4C95D",
        "brand": "URBAN SPOON",
        "headline": ["Good food.", "Good mood."],
        "sub": "Freshly made, locally sourced, served with care.",
        "cards": [("Breakfast", "Served 7–11am"), ("Lunch", "Served 12–4pm"), ("Dinner", "Served 6–10pm")],
    },
    {
        "slug": "ngo-donation-website",
        "title": "NGO, Church & Donation Website",
        "category": "Business Websites",
        "kind": "website",
        "c1": "#123C34", "c2": "#2D6A4F", "accent": "#F4D35E",
        "brand": "HOPE FOUNDATION",
        "headline": ["Together, we", "can do more."],
        "sub": "Supporting education, dignity and opportunity in our communities.",
        "cards": [("Our mission", "Why we exist"), ("Programmes", "What we do"), ("Get involved", "Join the work")],
    },
    {
        "slug": "jumia-style-online-store",
        "title": "Jumia-Style Online Store",
        "category": "Online Stores",
        "kind": "store",
        "c1": "#141D29", "c2": "#2A3B52", "accent": "#F68B1E",
        "brand": "KartMart",
        "banner": ("Mid-season sale", "Up to 40% off selected products"),
        "items": [("Wireless Headphones", "KSh 3,499", "#E0F2FE"), ("Smart Watch", "KSh 5,999", "#FCE7F3"), ("Running Sneakers", "KSh 4,200", "#FEF3C7"), ("Canvas Backpack", "KSh 2,850", "#DCFCE7")],
    },
    {
        "slug": "grocery-delivery-store",
        "title": "Grocery Delivery Store",
        "category": "Online Stores",
        "kind": "store",
        "c1": "#143B2C", "c2": "#2F7D5B", "accent": "#FFB703",
        "brand": "FreshCart",
        "banner": ("Fresh from the farm", "Same-day delivery in Kitale"),
        "items": [("Fresh Produce", "From KSh 80", "#DCFCE7"), ("Dairy & Eggs", "From KSh 120", "#FEF3C7"), ("Pantry Staples", "From KSh 150", "#FFE4E6"), ("Household", "From KSh 90", "#E0F2FE")],
    },
    {
        "slug": "school-management-system",
        "title": "School Management System",
        "category": "School Systems",
        "kind": "dashboard",
        "c1": "#102A43", "c2": "#1E4E8C", "accent": "#FFC247",
        "brand": "Bright Future Academy",
        "nav": ["Dashboard", "Students", "Fees", "Exams", "Reports"],
        "stats": [("Students", "842"), ("Fees collected", "86%"), ("Classes", "24"), ("Mean score", "78.4")],
        "chart_title": "Fee collection by term",
        "bars": [48, 62, 55, 74, 68, 91, 82],
        "table_title": "Recent admissions",
        "rows": [("Faith Wanjiku", "Form 1 · North", "Active"), ("Brian Otieno", "Form 2 · South", "Active"), ("Mercy Chebet", "Form 3 · East", "Active")],
    },
    {
        "slug": "exam-results-portal",
        "title": "Exam Results Portal",
        "category": "School Systems",
        "kind": "results",
        "c1": "#1E1B4B", "c2": "#4338CA", "accent": "#FBBF24",
        "brand": "Sunrise Secondary School",
        "headline": "Check your results",
        "sub": "Enter your index number and PIN to view your results.",
    },
    {
        "slug": "hotel-booking-website",
        "title": "Hotel & Lodge Booking Website",
        "category": "Booking & Hospitality",
        "kind": "booking",
        "c1": "#0F2E2E", "c2": "#1F6F78", "accent": "#E9C46A",
        "brand": "THE HAVEN",
        "headline": "Your quiet escape.",
        "sub": "Boutique rooms, garden views and thoughtful service.",
        "services": [("Deluxe Room", "KSh 8,500 / night"), ("Garden Suite", "KSh 12,000 / night"), ("Family Cottage", "KSh 16,500 / night")],
        "cta": "Check availability",
    },
    {
        "slug": "salon-spa-booking-system",
        "title": "Salon & Spa Booking System",
        "category": "Booking & Hospitality",
        "kind": "booking",
        "c1": "#2B1B2F", "c2": "#7B2D8B", "accent": "#FFAFCC",
        "brand": "GLOW STUDIO",
        "headline": "Time for you.",
        "sub": "Book your next appointment in under a minute.",
        "services": [("Braids & Weaves", "From KSh 1,500"), ("Facial & Skincare", "From KSh 2,000"), ("Massage", "From KSh 2,500")],
        "cta": "Book appointment",
    },
    {
        "slug": "sacco-management-dashboard",
        "title": "SACCO Management Dashboard",
        "category": "Finance & SACCO",
        "kind": "dashboard",
        "c1": "#0B2B26", "c2": "#146B50", "accent": "#FFD166",
        "brand": "Unity SACCO",
        "nav": ["Overview", "Members", "Savings", "Loans", "Reports"],
        "stats": [("Members", "1,240"), ("Savings", "KSh 8.4M"), ("Loan book", "KSh 3.1M"), ("Repayment", "92%")],
        "chart_title": "Monthly deposits",
        "bars": [42, 58, 51, 67, 74, 63, 88],
        "table_title": "Loan applications",
        "rows": [("Grace Mwikali", "KSh 120,000", "Approved"), ("Peter Barasa", "KSh 80,000", "Review"), ("Janet Nasimiyu", "KSh 200,000", "Approved")],
    },
    {
        "slug": "chama-savings-tracker",
        "title": "Chama & Group Savings Tracker",
        "category": "Finance & SACCO",
        "kind": "dashboard",
        "c1": "#3D2B1F", "c2": "#A65D2E", "accent": "#FFE8A3",
        "brand": "Tumaini Chama",
        "nav": ["Overview", "Members", "Contributions", "Payouts"],
        "stats": [("Members", "32"), ("Contributions", "96%"), ("Group pool", "KSh 480K"), ("Payouts", "4")],
        "chart_title": "Contributions this cycle",
        "bars": [70, 82, 74, 91, 86, 95, 88],
        "table_title": "Member standings",
        "rows": [("Grace W.", "KSh 30,000", "Paid"), ("Peter B.", "KSh 28,000", "Paid"), ("Janet N.", "KSh 22,000", "Due")],
    },
    {
        "slug": "client-portal-admin-dashboard",
        "title": "Client Portal & Admin Dashboard",
        "category": "Dashboards & Portals",
        "kind": "dashboard",
        "c1": "#172033", "c2": "#1D4ED8", "accent": "#F59E0B",
        "brand": "ClientDesk",
        "nav": ["Overview", "Clients", "Projects", "Documents", "Billing"],
        "stats": [("Clients", "128"), ("Open tickets", "14"), ("Projects", "23"), ("Documents", "340")],
        "chart_title": "Projects by status",
        "bars": [64, 48, 76, 58, 84, 72, 90],
        "table_title": "Recent client activity",
        "rows": [("Apex Ltd", "Website review", "Today"), ("Green Farms", "Invoice sent", "Yesterday"), ("Nova Studio", "New document", "2 days ago")],
    },
    {
        "slug": "developer-portfolio-website",
        "title": "Developer Portfolio Website",
        "category": "Landing Pages",
        "kind": "portfolio",
        "c1": "#111827", "c2": "#2B2118", "accent": "#F68B1E",
        "brand": "DANIEL SIMIYU",
        "headline": "I build useful things for the web.",
        "sub": "Full-stack developer · Kitale, Kenya",
        "cards": [("School system", "Python · Flask"), ("Online store", "JavaScript · SQLite"), ("Booking site", "HTML · CSS")],
    },
    {
        "slug": "event-conference-landing-page",
        "title": "Event & Conference Landing Page",
        "category": "Landing Pages",
        "kind": "landing",
        "c1": "#2A0A2E", "c2": "#9D174D", "accent": "#FFD166",
        "brand": "NEXUS 2026",
        "headline": "The ideas shaping tomorrow.",
        "sub": "A one-day gathering for founders, creators and builders.",
        "date": "14 MARCH 2026",
        "venue": "Kitale Convention Centre",
        "cta": "Get your ticket",
        "speakers": [("Amina Yusuf", "Founder, Soma"), ("David Kiptoo", "CTO,Rift Labs"), ("Lilian Achieng", "Design Lead")],
    },
]


def esc(value) -> str:
    return escape(str(value))


def text(x, y, value, size=14, fill="#111827", weight=600, anchor="start", spacing=None, opacity=None, family=FONT):
    extra = ""
    if spacing is not None:
        extra += f' letter-spacing="{spacing}"'
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}"{extra}>{esc(value)}</text>'
    )


def rect(x, y, w, h, rx=0, fill="#fff", opacity=None, stroke=None, sw=1):
    extra = ""
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    if stroke:
        extra += f' stroke="{stroke}" stroke-width="{sw}"'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{extra}/>'


def circle(cx, cy, r, fill, opacity=None, stroke=None, sw=1):
    extra = ""
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    if stroke:
        extra += f' stroke="{stroke}" stroke-width="{sw}"'
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{extra}/>'


def line(x1, y1, x2, y2, stroke="#E5E7EB", sw=1, opacity=None):
    extra = f' opacity="{opacity}"' if opacity is not None else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'


def pill(x, y, w, h, label, fill, color, size=11, weight=700):
    return (
        rect(x, y, w, h, h / 2, fill)
        + text(x + w / 2, y + h / 2 + size * 0.35, label, size, color, weight, "middle")
    )


def nav_bar(p, search=False, dark=False):
    if dark:
        bg = "#0B1220"
        fg = "#F9FAFB"
        muted = "#94A3B8"
        border = "rgba(255,255,255,0.10)"
    else:
        bg = "#FFFFFF"
        fg = "#111827"
        muted = "#6B7280"
        border = "#E5E7EB"
    out = [rect(0, 0, 1048, 56, 0, bg), line(0, 56, 1048, 56, border)]
    out.append(circle(34, 28, 11, p["accent"]))
    out.append(text(52, 33, p["brand"], 14, fg, 800, spacing=0.4))
    links = ["Home", "About", "Services", "Contact"]
    x = 292
    for link in links:
        out.append(text(x, 32, link, 10.5, muted, 600))
        x += 68
    if search:
        out.append(rect(520, 15, 300, 28, 6, "#F3F4F6"))
        out.append(text(534, 33, "Search products…", 9.5, "#9CA3AF", 500))
        out.append(circle(988, 28, 12, p["accent"]))
        out.append(text(988, 32, "2", 9, "#fff", 800, "middle"))
    else:
        out.append(rect(884, 15, 132, 28, 6, p["accent"]))
        out.append(text(950, 33, "Get in touch", 9.5, "#fff", 750, "middle"))
    return "".join(out)


def website_content(p):
    out = [nav_bar(p)]
    out.append(rect(0, 56, 1048, 254, 0, "#FFF9F1"))
    out.append(circle(1020, 80, 190, p["accent"], 0.12))
    out.append(circle(916, 310, 110, p["accent"], 0.08))
    out.append(
        pill(40, 90, 118, 24, "WELCOME", "#FFFFFF", p["accent"], 9, 800)
    )
    for i, headline in enumerate(p["headline"]):
        out.append(text(40, 152 + i * 38, headline, 32, "#17202E", 850, spacing=-0.8))
    out.append(text(40, 244, p["sub"], 11, "#6B7280", 500))
    out.append(rect(40, 264, 112, 31, 6, p["accent"]))
    out.append(text(96, 284, "Learn more", 9.5, "#fff", 750, "middle"))
    out.append(rect(162, 264, 96, 31, 6, "#FFFFFF", stroke="#E5E7EB"))
    out.append(text(210, 284, "Our work", 9.5, "#374151", 650, "middle"))

    out.append(rect(680, 86, 328, 182, 16, "#FFFFFF", stroke="#F0E5D8"))
    out.append(f'<rect x="680" y="86" width="328" height="182" rx="16" fill="url(#heroGradient)"/>')
    out.append(circle(928, 140, 55, "#FFFFFF", 0.12))
    out.append(circle(992, 236, 75, "#FFFFFF", 0.08))
    out.append(text(704, 137, "TRUSTED BY", 9, "#FFFFFF", 750, opacity=0.75, spacing=1.3))
    out.append(text(704, 167, "120+", 30, "#FFFFFF", 850))
    out.append(text(704, 188, "growing organisations", 9, "#FFFFFF", 500, opacity=0.8))
    out.append(rect(704, 208, 124, 34, 7, "#FFFFFF", 0.94))
    out.append(text(766, 229, "View our story", 9, "#17202E", 750, "middle"))

    cards = p["cards"]
    for i, (title, sub) in enumerate(cards):
        x = 40 + i * 324
        out.append(rect(x, 344, 308, 204, 12, "#FFFFFF", stroke="#E8EBF0"))
        out.append(f'<rect x="{x}" y="344" width="308" height="86" rx="12" fill="url(#cardGradient)"/>')
        out.append(circle(x + 254, 378, 42, "#FFFFFF", 0.12))
        out.append(circle(x + 40, 400, 18, "#FFFFFF", 0.2))
        out.append(text(x + 20, 464, title, 14, "#17202E", 800))
        out.append(text(x + 20, 486, sub, 9.5, "#6B7280", 500))
        out.append(rect(x + 20, 504, 86, 5, 2.5, "#F1F3F6"))
        out.append(rect(x + 20, 516, 56, 5, 2.5, "#F1F3F6"))
    return "".join(out)


def store_content(p):
    out = [nav_bar(p, search=True)]

    out.append(rect(0, 56, 1048, 38, 0, "#FFFFFF"))
    x = 30
    for label in ["All", "New in", "Electronics", "Fashion", "Home", "Deals"]:
        width = 17 + len(label) * 5.3
        out.append(pill(x, 64, width, 22, label, "#FFF4E6" if label == "All" else "#F6F7F9", "#B85F06" if label == "All" else "#667085", 8, 650))
        x += width + 8
    out.append(line(0, 94, 1048, 94, "#E5E7EB"))

    out.append(f'<rect x="30" y="110" width="988" height="76" rx="10" fill="url(#bannerGradient)"/>')
    out.append(circle(930, 110, 95, "#FFFFFF", 0.10))
    out.append(circle(1000, 190, 55, "#FFFFFF", 0.08))
    out.append(text(52, 145, p["banner"][0], 20, "#FFFFFF", 850))
    out.append(text(52, 166, p["banner"][1], 9.5, "#FFFFFF", 500, opacity=0.82))
    out.append(rect(838, 135, 106, 28, 5, "#FFFFFF"))
    out.append(text(891, 153, "Shop now", 9, "#17202E", 750, "middle"))

    for i, (name, price, tint) in enumerate(p["items"]):
        x = 30 + i * 250
        out.append(rect(x, 204, 232, 348, 12, "#FFFFFF", stroke="#E8EBF0"))
        out.append(rect(x, 204, 232, 168, 12, tint))
        out.append(circle(x + 116, 288, 52, "#FFFFFF", 0.45))
        out.append(rect(x + 82, 250, 68, 74, 10, "#FFFFFF", 0.75))
        out.append(circle(x + 197, 227, 21, "#FFFFFF", 0.85))
        out.append(text(x + 197, 231, "♡", 12, "#9CA3AF", 700, "middle"))
        out.append(text(x + 14, 396, name, 11.5, "#17202E", 750))
        out.append(text(x + 14, 414, "Free delivery", 8, "#10B981", 650))
        out.append(text(x + 14, 446, price, 15, "#17202E", 850))
        out.append(rect(x + 142, 432, 76, 25, 5, "#FFF4E6"))
        out.append(text(x + 180, 449, "Add to cart", 7.5, "#B85F06", 750, "middle"))
    out.append(text(30, 580, "Secure checkout · M-Pesa ready · Nationwide delivery", 8.5, "#98A2B3", 500))
    return "".join(out)


def dashboard_content(p):
    out = []
    out.append(rect(0, 0, 1048, 606, 0, "#F6F8FB"))
    out.append(rect(0, 0, 190, 606, 0, p["c1"]))
    out.append(circle(30, 34, 11, p["accent"]))
    out.append(text(48, 39, p["brand"][:16], 11.5, "#FFFFFF", 800))
    out.append(text(18, 86, "WORKSPACE", 7.5, "#FFFFFF", 700, opacity=0.35, spacing=1.2))
    nav = p["nav"]
    for i, label in enumerate(nav):
        y = 102 + i * 37
        if i == 0:
            out.append(rect(14, y - 18, 162, 29, 6, p["accent"], 0.18))
            out.append(rect(14, y - 18, 3, 29, 1.5, p["accent"]))
        fill = p["accent"] if i == 0 else "#FFFFFF"
        opacity = 1 if i == 0 else 0.55
        out.append(circle(30, y - 3, 4, fill, opacity))
        out.append(text(42, y + 1, label, 9, fill, 700 if i == 0 else 500, opacity=opacity))
    out.append(line(18, 514, 172, 514, "#FFFFFF", 1, 0.1))
    out.append(circle(31, 543, 12, p["accent"], 0.3))
    out.append(text(31, 547, "D", 10, "#FFFFFF", 800, "middle"))
    out.append(text(51, 540, "Daniel Simiyu", 8.5, "#FFFFFF", 700))
    out.append(text(51, 552, "Administrator", 7, "#FFFFFF", 450, opacity=0.45))

    out.append(rect(190, 0, 858, 56, 0, "#FFFFFF"))
    out.append(line(190, 56, 1048, 56, "#E5E7EB"))
    out.append(text(214, 34, "Overview", 15, "#17202E", 800))
    out.append(rect(814, 16, 152, 25, 5, "#F6F7F9"))
    out.append(text(826, 32, "Search anything…", 8, "#9CA3AF", 500))
    out.append(circle(980, 28, 12, "#FDE7D0"))
    out.append(text(980, 32, "DS", 7.5, "#B85F06", 800, "middle"))

    for i, (label, value) in enumerate(p["stats"]):
        x = 214 + i * 202
        out.append(rect(x, 76, 190, 82, 10, "#FFFFFF", stroke="#E8EBF0"))
        out.append(text(x + 14, 99, label, 8, "#6B7280", 600))
        out.append(text(x + 14, 130, value, 20, "#17202E", 850, spacing=-0.4))
        out.append(circle(x + 166, 99, 10, p["accent"], 0.2))
        out.append(rect(x + 14, 141, 58, 4, 2, "#EEF1F5"))

    out.append(rect(214, 176, 510, 232, 10, "#FFFFFF", stroke="#E8EBF0"))
    out.append(text(230, 201, p["chart_title"], 11, "#17202E", 800))
    out.append(text(230, 216, "Last 7 months", 7.5, "#9CA3AF", 500))
    out.append(pill(628, 188, 78, 20, "This year", "#F6F7F9", "#6B7280", 7, 650))
    for gy in range(4):
        y = 244 + gy * 35
        out.append(line(246, y, 704, y, "#EEF1F5"))
    bars = p["bars"]
    for i, value in enumerate(bars):
        x = 250 + i * 64
        height = 24 + value * 0.9
        y = 350 - height
        out.append(rect(x, y, 28, height, 4, p["accent"] if i == len(bars) - 1 else p["c2"], 0.95 if i == len(bars) - 1 else 0.55))
    for i, month in enumerate(["Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]):
        out.append(text(264 + i * 64, 368, month, 6.5, "#9CA3AF", 500, "middle"))

    out.append(rect(740, 176, 272, 232, 10, "#FFFFFF", stroke="#E8EBF0"))
    out.append(text(756, 201, "Completion rate", 11, "#17202E", 800))
    out.append(circle(876, 282, 56, "#F6F8FB"))
    out.append(circle(876, 282, 56, "none", stroke=p["accent"], sw=11))
    out.append(f'<circle cx="876" cy="282" r="56" fill="none" stroke="{p["c2"]}" stroke-width="11" stroke-dasharray="240 352" stroke-linecap="round" transform="rotate(-90 876 282)"/>')
    out.append(text(876, 287, "86%", 19, "#17202E", 850, "middle"))
    out.append(circle(760, 360, 4, p["accent"]))
    out.append(text(772, 363, "On track", 7.5, "#6B7280", 600))
    out.append(circle(760, 378, 4, "#E5E7EB"))
    out.append(text(772, 381, "Pending", 7.5, "#6B7280", 600))

    out.append(rect(214, 424, 798, 152, 10, "#FFFFFF", stroke="#E8EBF0"))
    out.append(text(230, 448, p["table_title"], 10.5, "#17202E", 800))
    out.append(line(230, 462, 996, 462, "#EEF1F5"))
    for i, (name, sub, status) in enumerate(p["rows"]):
        y = 486 + i * 28
        out.append(circle(240, y - 3, 8, p["accent"], 0.22))
        out.append(text(256, y, name, 8.5, "#374151", 650))
        out.append(text(440, y, sub, 8, "#9CA3AF", 500))
        out.append(pill(902, y - 12, 70, 18, status, "#ECFDF5", "#047857", 6.5, 700))
    return "".join(out)


def booking_content(p):
    out = [nav_bar(p)]
    out.append(rect(0, 56, 1048, 522, 0, "#FBFCFD"))
    out.append(f'<rect x="34" y="82" width="466" height="356" rx="16" fill="url(#heroGradient)"/>')
    out.append(circle(430, 140, 95, "#FFFFFF", 0.12))
    out.append(circle(500, 390, 120, "#FFFFFF", 0.07))
    out.append(pill(60, 318, 92, 22, "FEATURED", "#FFFFFF", p["c2"], 7.5, 800))
    out.append(text(60, 366, p["headline"], 26, "#FFFFFF", 850, spacing=-0.6))
    out.append(text(60, 389, p["sub"], 9, "#FFFFFF", 500, opacity=0.78))
    out.append(rect(60, 407, 104, 26, 5, "#FFFFFF"))
    out.append(text(112, 424, "Explore →", 8, p["c1"], 750, "middle"))

    out.append(rect(520, 82, 490, 356, 16, "#FFFFFF", stroke="#E8EBF0"))
    out.append(text(544, 116, p["cta"], 17, "#17202E", 850))
    out.append(text(544, 134, "Choose a date and we will confirm availability.", 8, "#8B95A5", 500))
    labels = [("Check in", "12 Mar 2026"), ("Check out", "16 Mar 2026"), ("Guests", "2 adults"), ("Room type", "Deluxe")]
    for i, (label, value) in enumerate(labels):
        x = 544 + (i % 2) * 226
        y = 154 + (i // 2) * 68
        out.append(text(x, y, label, 7.5, "#8B95A5", 650))
        out.append(rect(x, y + 8, 210, 38, 7, "#F8FAFC", stroke="#E5E7EB"))
        out.append(text(x + 11, y + 32, value, 9, "#17202E", 650))
    out.append(rect(544, 308, 442, 38, 7, p["accent"]))
    out.append(text(765, 332, p["cta"], 9.5, "#FFFFFF", 800, "middle"))
    out.append(text(544, 366, "No booking fee · Instant confirmation request", 7.5, "#9CA3AF", 500))
    out.append(line(544, 382, 986, 382, "#EEF1F5"))
    out.append(text(544, 403, "★★★★★  4.9 from recent guests", 8, "#B85F06", 650))

    for i, (name, price) in enumerate(p["services"]):
        x = 34 + i * 330
        out.append(rect(x, 468, 316, 94, 10, "#FFFFFF", stroke="#E8EBF0"))
        out.append(rect(x + 12, 480, 68, 68, 8, p["accent"], 0.18))
        out.append(circle(x + 46, 514, 17, "#FFFFFF", 0.6))
        out.append(text(x + 94, 504, name, 10.5, "#17202E", 750))
        out.append(text(x + 94, 522, price, 9, "#B85F06", 700))
        out.append(text(x + 94, 542, "View details →", 7.5, "#9CA3AF", 500))
    return "".join(out)


def landing_content(p):
    out = [nav_bar(p, dark=True)]
    out.append(rect(0, 56, 1048, 348, 0, "#1B0A21"))
    out.append(circle(900, 120, 220, p["accent"], 0.10))
    out.append(circle(1010, 380, 130, p["accent"], 0.08))
    out.append(pill(40, 94, 150, 26, p["date"], p["accent"], "#2A0A2E", 8, 850))
    out.append(text(40, 178, p["headline"], 37, "#FFFFFF", 880, spacing=-1.2))
    out.append(text(40, 208, p["sub"], 11, "#FFFFFF", 500, opacity=0.62))
    out.append(rect(40, 238, 132, 38, 7, p["accent"]))
    out.append(text(106, 262, p["cta"], 9.5, "#2A0A2E", 800, "middle"))
    out.append(rect(184, 238, 110, 38, 7, "#FFFFFF", 0.06, "#FFFFFF", 0.18))
    out.append(text(239, 262, "View agenda", 9.5, "#FFFFFF", 650, "middle"))
    out.append(text(40, 324, "◷  " + p["venue"], 9, "#FFFFFF", 550, opacity=0.65))

    out.append(rect(728, 96, 264, 262, 14, "#FFFFFF", 0.07, "#FFFFFF", 0.18))
    out.append(text(752, 130, "ONE-DAY PASS", 8.5, "#FFFFFF", 750, opacity=0.55, spacing=1.2))
    out.append(text(752, 176, "14", 54, p["accent"], 900))
    out.append(text(802, 166, "MAR", 13, "#FFFFFF", 800))
    out.append(text(802, 184, "2026", 10, "#FFFFFF", 600, opacity=0.6))
    out.append(line(752, 206, 968, 206, "#FFFFFF", 1, 0.15))
    out.append(text(752, 234, "Early bird ticket", 9, "#FFFFFF", 600, opacity=0.7))
    out.append(text(752, 260, "KSh 2,500", 23, "#FFFFFF", 850))
    out.append(rect(752, 284, 216, 36, 6, p["accent"]))
    out.append(text(860, 307, "Reserve your seat", 9, "#2A0A2E", 800, "middle"))
    out.append(text(752, 342, "Limited seats · Registration required", 7, "#FFFFFF", 500, opacity=0.45))

    out.append(text(40, 448, "Speakers", 13, "#17202E", 800))
    for i, (name, role) in enumerate(p["speakers"]):
        x = 40 + i * 324
        out.append(rect(x, 466, 310, 92, 10, "#FFFFFF", stroke="#E8EBF0"))
        out.append(circle(x + 38, 512, 22, p["accent"], 0.25))
        out.append(text(x + 38, 517, name[0], 14, p["c2"], 850, "middle"))
        out.append(text(x + 74, 505, name, 10.5, "#17202E", 750))
        out.append(text(x + 74, 523, role, 8, "#8B95A5", 500))
        out.append(text(x + 74, 541, "View profile →", 7, "#B85F06", 650))
    return "".join(out)


def results_content(p):
    out = [nav_bar(p)]
    out.append(rect(0, 56, 1048, 550, 0, "#F4F6FB"))
    out.append(circle(110, 140, 150, p["accent"], 0.10))
    out.append(circle(980, 540, 170, p["c2"], 0.07))

    out.append(rect(56, 104, 460, 410, 16, "#FFFFFF", stroke="#E6E9F2"))
    out.append(circle(110, 158, 24, p["accent"], 0.16))
    out.append(text(110, 165, "S", 18, p["c2"], 850, "middle"))
    out.append(text(56 + 24, 214, p["headline"], 25, "#1E1B4B", 850, spacing=-0.5))
    out.append(text(56 + 24, 238, p["sub"], 9, "#8B90A5", 500))
    out.append(text(80, 286, "Index number", 8, "#6B7280", 650))
    out.append(rect(80, 296, 404, 42, 7, "#F7F8FC", stroke="#E5E7EB"))
    out.append(text(94, 322, "e.g. 04201103001", 9.5, "#A0A7B5", 500))
    out.append(text(80, 366, "Exam PIN", 8, "#6B7280", 650))
    out.append(rect(80, 376, 404, 42, 7, "#F7F8FC", stroke="#E5E7EB"))
    out.append(text(94, 402, "••••••", 11, "#A0A7B5", 600))
    out.append(rect(80, 436, 404, 42, 7, p["c2"]))
    out.append(text(282, 462, "View results", 10, "#FFFFFF", 800, "middle"))
    out.append(text(282, 500, "Trouble signing in? Contact the exams office.", 7.5, "#9CA3AF", 500, "middle"))

    out.append(rect(548, 104, 444, 410, 16, "#FFFFFF", stroke="#E6E9F2"))
    out.append(text(576, 140, "RESULT SLIP", 8.5, "#8B90A5", 800, spacing=1.2))
    out.append(text(576, 174, "Faith Wanjiku", 18, "#1E1B4B", 850))
    out.append(text(576, 192, "Index 04201103001 · Form 3 North", 8.5, "#9CA3AF", 500))
    out.append(pill(860, 150, 100, 23, "PUBLISHED", "#ECFDF5", "#047857", 7, 800))
    out.append(line(576, 208, 964, 208, "#EEF1F5"))
    subjects = [("Mathematics", "A", "84"), ("English", "B+", "76"), ("Biology", "A-", "81"), ("History", "B", "72"), ("Business", "A", "86")]
    for i, (subject, grade, mark) in enumerate(subjects):
        y = 236 + i * 38
        out.append(text(576, y, subject, 9, "#374151", 650))
        out.append(text(846, y, mark, 9, "#6B7280", 600, "middle"))
        color = "#047857" if grade.startswith("A") else "#B45309"
        out.append(pill(910, y - 16, 44, 22, grade, "#ECFDF5" if grade.startswith("A") else "#FFF7ED", color, 7.5, 800))
        out.append(line(576, y + 12, 964, y + 12, "#F3F4F6"))
    out.append(rect(576, 436, 388, 50, 8, "#F8FAFC"))
    out.append(text(592, 458, "Mean score", 7.5, "#8B90A5", 600))
    out.append(text(592, 474, "80.4 (A-)", 12, "#1E1B4B", 850))
    out.append(text(796, 458, "Class position", 7.5, "#8B90A5", 600))
    out.append(text(796, 474, "3 of 42", 12, "#1E1B4B", 850))
    return "".join(out)


def portfolio_content(p):
    out = [rect(0, 0, 1048, 606, 0, "#0B1220"), nav_bar(p, dark=True)]
    out.append(rect(0, 56, 1048, 300, 0, "#0B1220"))
    out.append(circle(930, 120, 220, p["accent"], 0.08))
    out.append(circle(80, 380, 200, p["accent"], 0.04))
    out.append(circle(60, 160, 44, p["accent"], 0.95))
    out.append(text(60, 170, "DS", 22, "#0B1220", 900, "middle"))
    out.append(pill(60, 228, 146, 23, "AVAILABLE FOR WORK", "#FFFFFF", "#0B1220", 7, 800))
    out.append(text(60, 292, "Daniel Simiyu", 39, "#FFFFFF", 900, spacing=-1.2))
    out.append(text(60, 322, p["headline"], 13, "#94A3B8", 500))
    out.append(text(60, 348, p["sub"], 9, "#64748B", 500))
    out.append(rect(60, 368, 112, 33, 6, p["accent"]))
    out.append(text(116, 389, "View my work", 8.5, "#0B1220", 800, "middle"))
    out.append(rect(180, 368, 94, 33, 6, "#FFFFFF", 0.06, "#FFFFFF", 0.18))
    out.append(text(227, 389, "Contact me", 8.5, "#FFFFFF", 650, "middle"))

    out.append(rect(690, 100, 298, 222, 12, "#FFFFFF", 0.05, "#FFFFFF", 0.12))
    out.append(rect(690, 100, 298, 30, 12, "#FFFFFF", 0.06))
    out.append(circle(707, 115, 4, "#F87171"))
    out.append(circle(721, 115, 4, "#FBBF24"))
    out.append(circle(735, 115, 4, "#34D399"))
    code_lines = [
        ("01", "#64748B", "class Developer:"),
        ("02", "#94A3B8", "  name = 'Daniel Simiyu'"),
        ("03", "#94A3B8", "  stack = ['Python', 'Flask']"),
        ("04", "#94A3B8", "  location = 'Kitale, KE'"),
        ("05", "#F68B1E", "  available = True"),
    ]
    for i, (num, color, code) in enumerate(code_lines):
        y = 160 + i * 26
        out.append(text(706, y, num, 7.5, "#475569", 500, family=MONO))
        out.append(text(730, y, code, 8, color, 500, family=MONO))

    out.append(text(60, 438, "Selected projects", 11, "#FFFFFF", 800))
    for i, (name, tech) in enumerate(p["cards"]):
        x = 60 + i * 312
        out.append(rect(x, 456, 296, 116, 10, "#FFFFFF", 0.055, "#FFFFFF", 0.10))
        out.append(rect(x + 12, 468, 54, 54, 7, p["accent"], 0.18))
        out.append(circle(x + 39, 495, 14, p["accent"], 0.7))
        out.append(text(x + 80, 490, name, 10, "#FFFFFF", 750))
        out.append(text(x + 80, 508, tech, 7.5, "#94A3B8", 500))
        out.append(text(x + 80, 534, "View case study →", 7, p["accent"], 650))
    return "".join(out)


CONTENT_RENDERERS = {
    "website": website_content,
    "store": store_content,
    "dashboard": dashboard_content,
    "booking": booking_content,
    "landing": landing_content,
    "results": results_content,
    "portfolio": portfolio_content,
}


def build_svg(p):
    content = CONTENT_RENDERERS[p["kind"]](p)
    title = esc(p["title"])
    category = p["category"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="900" viewBox="0 0 1200 900" role="img" aria-label="{title} preview">
  <defs>
    <linearGradient id="bgGradient" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p["c1"]}"/>
      <stop offset="1" stop-color="{p["c2"]}"/>
    </linearGradient>
    <linearGradient id="heroGradient" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p["c2"]}"/>
      <stop offset="1" stop-color="{p["c1"]}"/>
    </linearGradient>
    <linearGradient id="cardGradient" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p["c1"]}"/>
      <stop offset="1" stop-color="{p["c2"]}"/>
    </linearGradient>
    <linearGradient id="bannerGradient" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{p["c1"]}"/>
      <stop offset="1" stop-color="{p["c2"]}"/>
    </linearGradient>
    <filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">
      <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000000" flood-opacity="0.38"/>
    </filter>
    <clipPath id="browserClip">
      <rect x="76" y="190" width="1048" height="650" rx="18"/>
    </clipPath>
    <pattern id="dotPattern" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.4" fill="#FFFFFF" opacity="0.16"/>
    </pattern>
  </defs>

  <rect width="1200" height="900" fill="url(#bgGradient)"/>
  <circle cx="1080" cy="72" r="250" fill="{p["accent"]}" opacity="0.08"/>
  <circle cx="70" cy="870" r="260" fill="{p["accent"]}" opacity="0.05"/>
  <circle cx="1128" cy="816" r="150" fill="#FFFFFF" opacity="0.035"/>
  <rect x="760" y="30" width="360" height="150" fill="url(#dotPattern)"/>

  <text x="76" y="69" font-family="{MONO}" font-size="11" font-weight="600" fill="#FFFFFF" opacity="0.55" letter-spacing="2.2">WEBSITESTORE / PACKAGE PREVIEW</text>
  <text x="76" y="126" font-family="{FONT}" font-size="43" font-weight="850" fill="#FFFFFF" letter-spacing="-1.3">{title}</text>
  <text x="76" y="159" font-family="{FONT}" font-size="12" font-weight="650" fill="{p["accent"]}" letter-spacing="1.5">{esc(category.upper())}</text>

  <g filter="url(#shadow)">
    <rect x="76" y="190" width="1048" height="650" rx="18" fill="#FFFFFF"/>
    <g clip-path="url(#browserClip)">
      <rect x="76" y="190" width="1048" height="44" fill="#F1F4F8"/>
      <circle cx="101" cy="212" r="5" fill="#FCA5A5"/>
      <circle cx="116" cy="212" r="5" fill="#FCD34D"/>
      <circle cx="131" cy="212" r="5" fill="#86EFAC"/>
      <rect x="404" y="200" width="392" height="24" rx="6" fill="#FFFFFF"/>
      <text x="600" y="216" font-family="{MONO}" font-size="8" fill="#9CA3AF" text-anchor="middle">websitestore.co.ke/preview</text>
      <g transform="translate(76,234)">
        {content}
      </g>
    </g>
    <rect x="76" y="190" width="1048" height="650" rx="18" fill="none" stroke="#FFFFFF" stroke-opacity="0.18"/>
  </g>

  <text x="1124" y="868" font-family="{MONO}" font-size="9" fill="#FFFFFF" opacity="0.35" text-anchor="end">WEBSITESTORE · KITALE, KENYA</text>
</svg>
'''


def placeholder_svg():
    p = {
        "slug": "placeholder",
        "title": "Your Next Project",
        "category": "Custom Build",
        "kind": "website",
        "c1": "#17202E",
        "c2": "#2A3B52",
        "accent": "#F68B1E",
        "brand": "WebsiteStore",
        "headline": ["A clear idea.", "A proper build."],
        "sub": "Websites and systems for Kenyan businesses, priced upfront.",
        "cards": [("Plan", "Define the scope"), ("Build", "Clean, tested code"), ("Launch", "Handover included")],
    }
    return build_svg(p)


def logo_svg():
    return '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="logoBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FCA43A"/>
      <stop offset="1" stop-color="#E97408"/>
    </linearGradient>
  </defs>
  <rect width="64" height="64" rx="15" fill="url(#logoBg)"/>
  <path d="M17 21h30l-3.2 27H20.2L17 21Z" fill="none" stroke="#FFFFFF" stroke-width="3.4" stroke-linejoin="round"/>
  <path d="M25 21v-3.5a7 7 0 0 1 14 0V21" fill="none" stroke="#FFFFFF" stroke-width="3.4" stroke-linecap="round"/>
  <path d="m27 33-3 3 3 3M37 33l3 3-3 3" fill="none" stroke="#FFFFFF" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for project in PROJECTS:
        (OUT / f"{project['slug']}.svg").write_text(build_svg(project), encoding="utf-8")
        print("wrote", project["slug"])
    (OUT.parent / "project-placeholder.svg").write_text(placeholder_svg(), encoding="utf-8")
    (OUT.parent / "logo.svg").write_text(logo_svg(), encoding="utf-8")
    print("wrote placeholder and logo")


if __name__ == "__main__":
    main()
