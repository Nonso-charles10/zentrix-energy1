import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "zentrix-energy-secret-key-2026")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///zentrix.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Staff Portal Password
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "zentrix2026")

# Email Notification Settings (Works with Gmail App Passwords or Zoho/cPanel SMTP)
MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp" + ".gmail.com")
MAIL_PORT = int(os.environ.get("MAIL_PORT", 465))
MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")          # e.g. zentrixenergy@gmail.com
MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")          # Your 16-character App Password
NOTIFY_EMAIL = os.environ.get("NOTIFY_EMAIL", MAIL_USERNAME) # Where quote alerts are delivered

db = SQLAlchemy(app)

# Database Model for Quote & Contact Requests
class QuoteRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    location = db.Column(db.String(120), nullable=False)
    package_interest = db.Column(db.String(120), nullable=False)
    payment_plan = db.Column(db.String(60), nullable=False)
    message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context(): 
        db.create_all()
# Zentrix Energy Solar & Inverter Packages
SOLAR_PACKAGES = [
    {
        "id": "starter-1kva",
        "name": "Zentrix Lite 1.5kVA / 12V",
        "category": "Home Essentials",
        "price": "₦685,000",
        "installment": "From ₦78,500 / month",
        "powers": "1 LED TV, 2 Standing Fans, Wi-Fi Router, Laptop & 8 LED Bulbs",
        "specs": [
            "1.5kVA Pure Sine Wave Hybrid Inverter",
            "1 x 220Ah Tubular Deep Cycle Battery",
            "2 x 450W Monocrystalline Solar Panels",
            "Complete Accessories & Certified Installation",
        ],
        "badge": "Best for Apartments",
    },
    {
        "id": "home-3kva",
        "name": "Zentrix Home 3.5kVA / 24V",
        "category": "Family Home",
        "price": "₦1,590,000",
        "installment": "From ₦182,000 / month",
        "powers": "1 Inverter AC (1HP) or Medium Fridge, TV, Fans, Decoder & Lights",
        "specs": [
            "3.5kVA MPPT Hybrid Inverter",
            "2 x 220Ah Deep Cycle Batteries (or 2.5kWh Lithium Option)",
            "4 x 550W Monocrystalline Solar Panels",
            "2-Year Warranty + Free Lagos Delivery",
        ],
        "badge": "Most Popular",
    },
    {
        "id": "pro-5kva",
        "name": "Zentrix Pro 5kVA / 48V Lithium",
        "category": "Duplex & Office",
        "price": "₦3,250,000",
        "installment": "From ₦365,000 / month",
        "powers": "2 Inverter ACs, Freezer, Fridge, Pumping Machine, TVs & Full Lighting",
        "specs": [
            "5kVA 48V Smart Hybrid Inverter",
            "5.12kWh LiFePO4 Wall-Mount Lithium Battery",
            "6 x 550W Half-Cut Mono Solar Panels",
            "5-Year Battery Warranty & Surge Protection",
        ],
        "badge": "Lithium Power",
    },
    {
        "id": "enterprise-10kva",
        "name": "Zentrix Max 10kVA / 48V Commercial",
        "category": "Commercial & Estates",
        "price": "₦6,400,000",
        "installment": "Custom Corporate Plan",
        "powers": "Multiple ACs, Office Workstations, Cold Storage, Security & Heavy Loads",
        "specs": [
            "10kVA Dual-MPPT Hybrid Inverter System",
            "10.24kWh LiFePO4 Lithium Battery Bank",
            "12 x 550W Tier-1 Solar Panels",
            "Dedicated Site Audit & Priority Support",
        ],
        "badge": "Heavy Duty",
    },
]

COMPANY_INFO = {
    "name": "Zentrix Energy",
    "tagline": "Power, Perfected",
    "phone": "07068889883",
    "whatsapp": "2347068889883",
    "email": "hello@zentrixenergy.ng",
    "location": "Lagos & Nationwide Delivery, Nigeria",
}

from urllib.parse import urlencode

@app.context_processor
def inject_company_info():
    raw_phone = str(COMPANY_INFO.get("whatsapp", "2347068889883")).strip()
    clean_phone = "".join(filter(str.isdigit, raw_phone))

    params = urlencode({
        "phone": clean_phone,
        "text": "Hello Zentrix Energy, I would like to make an inquiry."
    })

    scheme = "https"
    host = "https://whatsapp.com"
    path = "/send"
    whatsapp_url = f"{scheme}://{host}{path}?{params}"

    return dict(company=COMPANY_INFO, whatsapp_url=whatsapp_url)


def send_quote_notification(quote):
    """Sends an instant email alert to Zentrix Energy when a new quote is submitted."""
    if not MAIL_USERNAME or not MAIL_PASSWORD or not NOTIFY_EMAIL:
        return  # Skip quietly if SMTP credentials aren't configured yet

    msg = EmailMessage()
    msg["Subject"] = f"⚡ New Solar Quote Request: {quote.full_name} ({quote.package_interest})"
    msg["From"] = MAIL_USERNAME
    msg["To"] = NOTIFY_EMAIL

    body = f"""New Solar Quote Request on Zentrix Energy!

Customer Name: {quote.full_name}
Phone / WhatsApp: {quote.phone}
Email: {quote.email or 'Not provided'}
Location: {quote.location}

Package Interest: {quote.package_interest}
Payment Plan: {quote.payment_plan}

Appliances / Notes:
{quote.message or 'No extra notes provided.'}

Submitted at: {quote.created_at.strftime('%d %b %Y, %H:%M UTC')}
"""
    msg.set_content(body)

    try:
        with smtplib.SMTP_SSL(MAIL_SERVER, MAIL_PORT) as smtp:
            smtp.login(MAIL_USERNAME, MAIL_PASSWORD)
            smtp.send_message(msg)
    except Exception as e:
        print(f"[Email Alert Warning] Could not send email: {e}")

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in to access the Staff Lead Portal.", "error")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_company_info():
    return {"company": COMPANY_INFO}

@app.route("/")
def index():
    return render_template("index.html", packages=SOLAR_PACKAGES)

@app.route("/packages")
def packages():
    return render_template("packages.html", packages=SOLAR_PACKAGES)

@app.route("/contact", methods=["GET", "POST"])
def contact():
    selected_package = request.args.get("package", "")
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        location = request.form.get("location", "").strip()
        package_interest = request.form.get("package_interest", "Custom Solar System").strip()
        payment_plan = request.form.get("payment_plan", "Outright Purchase").strip()
        message = request.form.get("message", "").strip()

        if not full_name or not phone or not location:
            flash("Please fill in your name, phone number, and location.", "error")
            return redirect(url_for("contact", package=package_interest))

        new_quote = QuoteRequest(
            full_name=full_name,
            phone=phone,
            email=email,
            location=location,
            package_interest=package_interest,
            payment_plan=payment_plan,
            message=message,
        )
        db.session.add(new_quote)
        db.session.commit()

        # Send instant email notification without blocking user confirmation
        try:
            send_quote_notification(new_quote)
        except Exception as e:
            app.logger.error(f"Email notification failed: {e}")

        flash(
            f"Thank you, {full_name}! Your quote request has been received. A Zentrix Energy engineer will contact you shortly.",
            "success",
        )
        return redirect(url_for("contact"))

    return render_template(
        "contact.html",
        packages=SOLAR_PACKAGES,
        selected_package=selected_package,
    )

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Welcome back to the Staff Lead Portal.", "success")
            return redirect(url_for("admin_inquiries"))
        flash("Incorrect staff password. Please try again.", "error")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/admin/inquiries")
@admin_required
def admin_inquiries():
    inquiries = QuoteRequest.query.order_by(QuoteRequest.created_at.desc()).all()
    return render_template("inquiries.html", inquiries=inquiries)

if __name__ == "__main__":
    app.run(debug=True)
