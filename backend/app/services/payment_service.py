import os
import razorpay
import uuid
import logging
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from ..config import settings
from ..models import Service, Order, Payment

logger = logging.getLogger(__name__)


def get_configured_razorpay_client() -> razorpay.Client:
    """Initializes a real Razorpay Client from settings/env or raises HTTP 503."""
    rzp_id = (settings.razorpay_key_id or os.getenv("RAZORPAY_KEY_ID") or "").strip()
    rzp_secret = (settings.razorpay_key_secret or os.getenv("RAZORPAY_KEY_SECRET") or "").strip()
    if not rzp_id or not rzp_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay payment gateway is not configured on the server.",
        )
    return razorpay.Client(auth=(rzp_id, rzp_secret))


def create_order_transaction(db: Session, service: Service, user_id: str) -> Order:
    """
    Creates a real Razorpay order and persists the pending Order record in PostgreSQL.
    Never generates simulated `order_sim_` transactions.
    """
    client = get_configured_razorpay_client()
    receipt_no = f"rcpt_{uuid.uuid4().hex[:12]}"
    amount_in_rupees = service.price
    amount_in_paise = int(round(amount_in_rupees * 100))

    try:
        logger.info(f"Creating Razorpay order for service: {service.title} ({amount_in_rupees} {service.currency})")
        rzp_order = client.order.create(
            data={
                "amount": amount_in_paise,
                "currency": service.currency,
                "receipt": receipt_no,
                "payment_capture": 1,
            }
        )
        razorpay_order_id = rzp_order["id"]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Razorpay order generation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to create payment order with Razorpay: {str(e)}",
        )

    db_order = Order(
        user_id=user_id,
        service_id=service.id,
        razorpay_order_id=razorpay_order_id,
        amount=amount_in_rupees,
        currency=service.currency,
        payment_status="pending",
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return db_order


def verify_payment_signature_and_log(
    db: Session,
    order_id: str,
    payment_id: str,
    signature: str,
    billing_name: str,
    email: str,
) -> Payment:
    """
    Cryptographically verifies Razorpay HMAC signature, updates Order, logs Payment, and sends receipt.
    """
    db_order = db.query(Order).filter(Order.razorpay_order_id == order_id).first()
    if not db_order:
        raise ValueError("Matching Order not found in database record logs.")

    client = get_configured_razorpay_client()
    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature,
            }
        )
    except Exception as e:
        logger.error(f"Razorpay signature check failed: {str(e)}")
        raise ValueError("Cryptographic payment signature verification failed. Transaction invalid.")

    db_order.payment_status = "paid"

    receipt_no = f"INV_{uuid.uuid4().hex[:10].upper()}"
    db_payment = Payment(
        order_id=db_order.id,
        razorpay_payment_id=payment_id,
        razorpay_signature=signature,
        amount=db_order.amount,
        payment_method="NetBanking/UPI/Card",
        status="captured",
        receipt_number=receipt_no,
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    db.refresh(db_order)

    if email:
        email_html = generate_payment_confirmation_email_html(db_order, db_payment, billing_name, email)
        from .email_service import send_email
        send_email(email, f"Aura Routes AI Payment Receipt - {db_order.service_title}", email_html)

    return db_payment

def generate_payment_confirmation_email_html(order: Order, payment: Payment, billing_name: str, email: str) -> str:
    """
    Generates a professional HTML transaction invoice template for client confirmation.
    """
    support_email = os.getenv("SUPPORT_EMAIL", "support@auraroutes.com")
    
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Aura Routes AI Payment Invoice</title>
  <style>
    body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #f9fafb; margin: 0; padding: 40px 0; color: #1f2937; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); overflow: hidden; }}
    .header {{ background-color: #2563eb; color: #ffffff; padding: 32px; text-align: center; }}
    .header h1 {{ margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }}
    .header p {{ margin: 8px 0 0 0; font-size: 14px; color: #93c5fd; }}
    .content {{ padding: 32px; }}
    .greeting {{ font-size: 16px; font-weight: bold; margin-bottom: 20px; }}
    .summary-table {{ width: 100%; border-collapse: collapse; margin: 24px 0; }}
    .summary-table th {{ text-align: left; padding: 12px; border-bottom: 2px solid #f3f4f6; font-size: 11px; text-transform: uppercase; color: #9ca3af; font-weight: bold; }}
    .summary-table td {{ padding: 16px 12px; border-bottom: 1px solid #f3f4f6; font-size: 14px; }}
    .summary-table td.price {{ text-align: right; font-weight: bold; }}
    .summary-table th.price-hdr {{ text-align: right; }}
    .total-row {{ font-weight: bold; background-color: #f9fafb; }}
    .meta-box {{ background-color: #f3f4f6; border-radius: 12px; padding: 16px; font-size: 12px; color: #4b5563; margin-bottom: 24px; line-height: 1.6; }}
    .meta-box strong {{ color: #1f2937; }}
    .footer {{ text-align: center; font-size: 12px; color: #9ca3af; padding: 24px; border-t: 1px solid #f3f4f6; background-color: #fafafa; }}
    .cta-btn {{ display: inline-block; background-color: #2563eb; color: #ffffff !important; padding: 12px 28px; border-radius: 9999px; text-decoration: none; font-size: 14px; font-weight: bold; margin: 16px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Aura Routes AI</h1>
      <p>Payment Invoice & Confirmation</p>
    </div>
    <div class="content">
      <div class="greeting">Dear {billing_name},</div>
      <p>Thank you for your purchase. We have successfully processed your transaction, and your requested service is now active in your dashboard lifecycle logs.</p>
      
      <table class="summary-table">
        <thead>
          <tr>
            <th>Item Purchased</th>
            <th class="price-hdr">Price</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>{order.service.title}<br><span style="font-size: 11px; color:#9ca3af;">{order.service.short_description}</span></td>
            <td class="price">₹{order.amount:.2f}</td>
          </tr>
          <tr class="total-row">
            <td>Total Paid (including GST)</td>
            <td class="price">₹{order.amount:.2f}</td>
          </tr>
        </tbody>
      </table>

      <div class="meta-box">
        <strong>TRANSACTION INFO:</strong><br>
        Invoice Receipt Number: {payment.receipt_number}<br>
        Razorpay Order ID: {order.razorpay_order_id}<br>
        Razorpay Payment ID: {payment.razorpay_payment_id}<br>
        Transaction Timestamp: {payment.transaction_date.strftime('%Y-%m-%d %H:%M:%S UTC')}
      </div>

      <div style="text-align: center;">
        <a href="https://auraroutes.com/dashboard" class="cta-btn">Access Your Purchased Service</a>
      </div>

      <p style="font-size:12px; color:#6b7280; text-align: center; margin-top:20px;">
        For technical assistance, email <a href="mailto:{support_email}">{support_email}</a>.
      </p>
    </div>
    <div class="footer">
      © {datetime.utcnow().year} Aura Routes AI • Innovation Arcade, Sector 5, HSR Layout, Bengaluru, India
    </div>
  </div>
</body>
</html>
"""

def seed_initial_services(db: Session):
    """
    Populates the Service catalog table if it is currently empty.
    """
        
    logger.info("Seeding initial service packages into the database...")
    initial_services = [
        {
            "slug": "ai-sop-generator",
            "title": "AI SOP Generator",
            "short_description": "Auto-draft premium Statements of Purpose.",
            "description": "Utilize context-aware LLM architectures to compile structured Statements of Purpose aligned to destination-specific guidelines.",
            "price": 999.00,
            "currency": "INR",
            "icon": "FileText",
            "badge": "Popular",
            "display_order": 1,
            "features": ["3 Complete SOP drafts", "Grammar & structure checking", "Covers 15+ majors", "Instant export to PDF/DOC"]
        },
        {
            "slug": "ai-doc-checker",
            "title": "AI Document Checker",
            "short_description": "Validate transcripts and credentials.",
            "description": "Upload academic transcripts and recommendation files to scan for gaps against targeted university check gates.",
            "price": 499.00,
            "currency": "INR",
            "icon": "SearchCode",
            "badge": "Best Value",
            "display_order": 2,
            "features": ["5 Document scans", "Verify against target requirements", "GPA conversion calculator", "Feedback report"]
        },
        {
            "slug": "ai-visa-doc-checker",
            "title": "AI Visa Document Checker",
            "short_description": "Optimize visa files for approvals.",
            "description": "Perform structural audits of sponsor letters, logs, and passport scans to eliminate error points prior to submission.",
            "price": 699.00,
            "currency": "INR",
            "icon": "ShieldCheck",
            "badge": "New",
            "display_order": 3,
            "features": ["2 Complete visa scans", "Financial sponsor audit", "Immigration check rules", "Pre-refusal validation logs"]
        },
        {
            "slug": "ai-eligibility-premium",
            "title": "AI Eligibility Premium Report",
            "short_description": "Deep-dive immigration evaluation logs.",
            "description": "Acquire detailed breakdowns of strengths, weaknesses, university target lists, and visa probability meters.",
            "price": 799.00,
            "currency": "INR",
            "icon": "Sparkles",
            "badge": "Popular",
            "display_order": 4,
            "features": ["Comprehensive 10-page report", "Score card breakdown", "10 University matches", "Personalized improvements checklist"]
        },
        {
            "slug": "study-abroad-consultation",
            "title": "Study Abroad Consultation",
            "short_description": "1-on-1 advisor slot booking.",
            "description": "Book a live 45-minute virtual meeting with our senior advisors to map profiles and shortlists.",
            "price": 999.00,
            "currency": "INR",
            "icon": "GraduationCap",
            "badge": "Best Value",
            "display_order": 5,
            "features": ["45 Min zoom call", "Course & country mapping", "Scholarship guidance", "Application checklist planning"]
        },
        {
            "slug": "mbbs-abroad-consultation",
            "title": "MBBS Abroad Consultation",
            "short_description": "NMC approved medical pathways guidance.",
            "description": "Comprehensive mapping session for medical aspirants targeting approved medical colleges in Georgia, Kazakhstan, or Egypt.",
            "price": 1499.00,
            "currency": "INR",
            "icon": "Stethoscope",
            "badge": "Best Value",
            "display_order": 6,
            "features": ["60 Min NMC pathway call", "Eligibility checks and translations", "Collateral loan advice", "NEXT/USMLE prep guidance"]
        },
        {
            "slug": "tier-2-country-access",
            "title": "Tier 2 Country Access Upgrade",
            "short_description": "Unlock 20+ destination countries.",
            "description": "Access additional study destinations like Poland, Italy, Finland, Portugal, Philippines, Kazakhstan, etc. in your AI Eligibility report.",
            "price": 399.00,
            "currency": "INR",
            "icon": "Globe",
            "badge": "New",
            "display_order": 7,
            "features": ["Unlock 20+ countries", "Access Poland, Italy, Finland", "Valid for all future reports", "Includes premium visa checklists"]
        },
        {
            "slug": "tier-3-country-access",
            "title": "Tier 3 Country Access Upgrade",
            "short_description": "Unlock ALL destinations.",
            "description": "Gain lifetime evaluation access for all 40+ countries globally in the AI Eligibility Checker and Matchers.",
            "price": 999.00,
            "currency": "INR",
            "icon": "Crown",
            "badge": "Popular",
            "display_order": 8,
            "features": ["Unlock all 40+ global countries", "Includes Tier 2 countries", "Direct admissions checks", "Priority mentoring slot support"]
        }
    ]

    for s_data in initial_services:
        existing = db.query(Service).filter(Service.slug == s_data["slug"]).first()
        if existing:
            continue
        db_service = Service(
            slug=s_data["slug"],
            title=s_data["title"],
            description=s_data["description"],
            short_description=s_data["short_description"],
            price=s_data["price"],
            currency=s_data["currency"],
            icon=s_data["icon"],
            badge=s_data["badge"],
            display_order=s_data["display_order"],
            features=s_data["features"]
        )
        db.add(db_service)
        
    db.commit()
    logger.info("Database seeding completed.")

def seed_dashboard_defaults(db: Session):
    """Deprecated: real user dashboard records are created only for authenticated users."""
    return None

def seed_universities(db: Session):
    """
    Seeds a catalog of 20+ top global universities into the database (Module 8).
    """
    from ..models import University
    
    if db.query(University).count() > 0:
        return
        
    logger.info("Seeding top global universities database...")
    unis = [
        # USA
        {"name": "MIT (Massachusetts Institute of Technology)", "country": "USA", "world_ranking": 1, "tuition_fee_range": "$55,000 - $60,000 USD", "average_living_cost": "$18,000 - $22,000 USD", "admission_rate": "7%"},
        {"name": "Stanford University", "country": "USA", "world_ranking": 2, "tuition_fee_range": "$54,000 - $58,000 USD", "average_living_cost": "$19,000 - $23,000 USD", "admission_rate": "4%"},
        {"name": "Harvard University", "country": "USA", "world_ranking": 4, "tuition_fee_range": "$56,000 - $62,000 USD", "average_living_cost": "$20,000 - $24,000 USD", "admission_rate": "5%"},
        {"name": "NYU (New York University)", "country": "USA", "world_ranking": 38, "tuition_fee_range": "$52,000 - $58,000 USD", "average_living_cost": "$22,000 - $26,000 USD", "admission_rate": "12%"},
        # Canada
        {"name": "University of Toronto", "country": "Canada", "world_ranking": 21, "tuition_fee_range": "$38,000 - $58,000 CAD", "average_living_cost": "$18,000 - $22,000 CAD", "admission_rate": "43%"},
        {"name": "UBC (University of British Columbia)", "country": "Canada", "world_ranking": 34, "tuition_fee_range": "$36,000 - $52,000 CAD", "average_living_cost": "$17,000 - $20,000 CAD", "admission_rate": "50%"},
        {"name": "McGill University", "country": "Canada", "world_ranking": 30, "tuition_fee_range": "$35,000 - $48,000 CAD", "average_living_cost": "$16,000 - $19,000 CAD", "admission_rate": "46%"},
        {"name": "University of Waterloo", "country": "Canada", "world_ranking": 112, "tuition_fee_range": "$32,000 - $45,000 CAD", "average_living_cost": "$15,000 - $18,000 CAD", "admission_rate": "53%"},
        # UK
        {"name": "University of Oxford", "country": "UK", "world_ranking": 3, "tuition_fee_range": "£28,000 - £42,000 GBP", "average_living_cost": "£12,000 - £15,000 GBP", "admission_rate": "17%"},
        {"name": "University of Cambridge", "country": "UK", "world_ranking": 5, "tuition_fee_range": "£30,000 - £44,000 GBP", "average_living_cost": "£12,000 - £16,000 GBP", "admission_rate": "21%"},
        {"name": "Imperial College London", "country": "UK", "world_ranking": 6, "tuition_fee_range": "£32,000 - £40,000 GBP", "average_living_cost": "£14,000 - £18,000 GBP", "admission_rate": "15%"},
        {"name": "UCL (University College London)", "country": "UK", "world_ranking": 9, "tuition_fee_range": "£26,000 - £36,000 GBP", "average_living_cost": "£13,000 - £17,000 GBP", "admission_rate": "29%"},
        # Germany
        {"name": "TUM (Technical University of Munich)", "country": "Germany", "world_ranking": 37, "tuition_fee_range": "€0 - €6,000 EUR", "average_living_cost": "€11,000 - €13,000 EUR", "admission_rate": "8%"},
        {"name": "LMU Munich (Ludwig Maximilian University)", "country": "Germany", "world_ranking": 54, "tuition_fee_range": "€0 - €3,000 EUR", "average_living_cost": "€11,000 - €12,000 EUR", "admission_rate": "10%"},
        {"name": "Heidelberg University", "country": "Germany", "world_ranking": 65, "tuition_fee_range": "€0 - €3,000 EUR", "average_living_cost": "€10,000 - €12,000 EUR", "admission_rate": "15%"},
        # Australia
        {"name": "University of Melbourne", "country": "Australia", "world_ranking": 14, "tuition_fee_range": "$36,000 - $50,000 AUD", "average_living_cost": "$21,000 - $25,000 AUD", "admission_rate": "70%"},
        {"name": "University of Sydney", "country": "Australia", "world_ranking": 19, "tuition_fee_range": "$38,000 - $48,000 AUD", "average_living_cost": "$22,000 - $26,000 AUD", "admission_rate": "30%"},
        {"name": "UNSW Sydney", "country": "Australia", "world_ranking": 19, "tuition_fee_range": "$35,000 - $46,000 AUD", "average_living_cost": "$21,000 - $24,000 AUD", "admission_rate": "60%"},
        # Ireland
        {"name": "Trinity College Dublin", "country": "Ireland", "world_ranking": 81, "tuition_fee_range": "€18,000 - €26,000 EUR", "average_living_cost": "€12,000 - €15,000 EUR", "admission_rate": "33%"},
        {"name": "UCD (University College Dublin)", "country": "Ireland", "world_ranking": 171, "tuition_fee_range": "€16,000 - €24,000 EUR", "average_living_cost": "€11,000 - €14,000 EUR", "admission_rate": "38%"},
        # New Zealand
        {"name": "University of Auckland", "country": "New Zealand", "world_ranking": 68, "tuition_fee_range": "$32,000 - $44,000 NZD", "average_living_cost": "$18,000 - $22,000 NZD", "admission_rate": "45%"}
    ]
    
    for u in unis:
        uni_rec = University(
            name=u["name"],
            country=u["country"],
            world_ranking=u["world_ranking"],
            tuition_fee_range=u["tuition_fee_range"],
            average_living_cost=u["average_living_cost"],
            admission_rate=u["admission_rate"]
        )
        db.add(uni_rec)
        
    db.commit()
    logger.info("Universities seeded successfully.")

def seed_applications(db: Session):
    """Deprecated: user applications are created explicitly by authenticated users."""
    return None

def seed_scholarships(db: Session):
    """
    Seeds a catalog of top global scholarships into the database (Module 11).
    """
    from ..models import Scholarship
    
    if db.query(Scholarship).count() > 0:
        return
        
    logger.info("Seeding global scholarships database catalog...")
    scholars = [
        {
            "name": "Fulbright-Nehru Master's Fellowships",
            "provider": "USIEF (United States-India Educational Foundation)",
            "country": "USA",
            "university": "All USA Universities",
            "funding_amount": "$45,000 USD / Year",
            "coverage": "Full Tuition, Living Stipend, Travel Airfare, Health Insurance",
            "eligibility_criteria": "GPA 80% equivalent. Minimum 3 years work experience. IELTS 7.0+ overall.",
            "difficulty_level": "High",
            "deadline": "2026-05-15",
            "website_placeholder": "https://www.usief.org.in"
        },
        {
            "name": "Commonwealth Master's Scholarships",
            "provider": "CSC (Commonwealth Scholarship Commission)",
            "country": "UK",
            "university": "All UK Universities",
            "funding_amount": "£25,000 GBP / Year",
            "coverage": "Full Tuition, Airfare, Monthly Living Allowance, Thesis Grant",
            "eligibility_criteria": "GPA 85% equivalent. Cannot afford to study without this funding.",
            "difficulty_level": "High",
            "deadline": "2025-10-15",
            "website_placeholder": "https://cscuk.fcdo.gov.uk"
        },
        {
            "name": "DAAD Development-Related Postgraduate Courses (EPOS)",
            "provider": "DAAD (German Academic Exchange Service)",
            "country": "Germany",
            "university": "All German Public Universities",
            "funding_amount": "€11,000 EUR / Year",
            "coverage": "Monthly Stipend (€934), Travel Allowance, Health Insurance",
            "eligibility_criteria": "At least 2 years professional experience. IELTS 6.5+.",
            "difficulty_level": "Medium",
            "deadline": "2025-11-30",
            "website_placeholder": "https://www.daad.de"
        },
        {
            "name": "Ontario Graduate Scholarship (OGS)",
            "provider": "Government of Ontario",
            "country": "Canada",
            "university": "Ontario Universities (U of T, Waterloo, McMaster)",
            "funding_amount": "$15,000 CAD / Year",
            "coverage": "Partial Tuition Offset",
            "eligibility_criteria": "A- average in last 2 years. Registered in graduate studies.",
            "difficulty_level": "Medium",
            "deadline": "2026-01-31",
            "website_placeholder": "https://osap.gov.on.ca"
        },
        {
            "name": "Chevening Scholarships",
            "provider": "FCDO (Foreign, Commonwealth & Development Office)",
            "country": "UK",
            "university": "All UK Universities",
            "funding_amount": "£28,000 GBP / Year",
            "coverage": "Full Tuition, Living Allowance, Arrival/Departure Allowances",
            "eligibility_criteria": "At least 2 years work experience. Commitment to return to home country for 2 years.",
            "difficulty_level": "High",
            "deadline": "2025-11-05",
            "website_placeholder": "https://www.chevening.org"
        }
    ]

    for s in scholars:
        db_s = Scholarship(
            name=s["name"],
            provider=s["provider"],
            country=s["country"],
            university=s["university"],
            funding_amount=s["funding_amount"],
            coverage=s["coverage"],
            eligibility_criteria=s["eligibility_criteria"],
            difficulty_level=s["difficulty_level"],
            deadline=s["deadline"],
            website_placeholder=s["website_placeholder"]
        )
        db.add(db_s)
        
    db.commit()
    logger.info("Scholarship catalog seeded successfully.")

def seed_whatsapp_defaults(db: Session):
    """
    Seeds default notification templates and preferences for guest_user (Module 9 Extension).
    """
    from ..models import NotificationTemplate, UserNotificationPreference
    
    # 1. Templates Seeding
    if db.query(NotificationTemplate).count() == 0:
        logger.info("Seeding reusable WhatsApp templates...")
        templates = [
            {
                "name": "Welcome Message",
                "event": "STUDENT_REGISTERED",
                "template": "Hi {{student_name}} 👋\n\nWelcome to Aura Routes AI! Prepare your study abroad files with premium AI assistance.\n\nBest,\nAura Routes AI"
            },
            {
                "name": "Eligibility Completion",
                "event": "ELIGIBILITY_COMPLETED",
                "template": "Hi {{student_name}} 👋\n\nYour AI Study Eligibility Report has been successfully generated. You can now view it on your dashboard.\n\nBest,\nAura Routes AI Team"
            },
            {
                "name": "Payment Successful Confirmation",
                "event": "PAYMENT_SUCCESS",
                "template": "Hi {{student_name}} 👋\n\nThank you! We've received your payment of {{amount}} for the {{service_name}} package.\n\nThank you,\nAura Routes AI"
            },
            {
                "name": "Payment Failed Warning",
                "event": "PAYMENT_FAILED",
                "template": "Hi {{student_name}} 👋\n\nAlert! Your payment transaction of {{amount}} for {{service_name}} was declined.\n\nSupport,\nAura Routes AI"
            },
            {
                "name": "SOP Ready Alert",
                "event": "SOP_GENERATED",
                "template": "Hi {{student_name}} 👋\n\nYour AI Statement of Purpose (SOP) is ready for download in your workspace. Check it out!\n\nBest,\nAura Routes AI"
            },
            {
                "name": "Document Scan Audit Completed",
                "event": "DOCUMENT_CHECK_COMPLETED",
                "template": "Hi {{student_name}} 👋\n\nOur AI Document Checker has finished analyzing your uploaded files. Gaps report is generated.\n\nBest,\nAura Routes AI"
            },
            {
                "name": "Consultation Booked Alert",
                "event": "CONSULTATION_BOOKED",
                "template": "Hi {{student_name}} 👋\n\nYour consultation session with {{consultant_name}} has been booked for {{date_time}}.\n\nBest,\nAura Routes AI"
            }
        ]
        for t in templates:
            db.add(NotificationTemplate(
                name=t["name"],
                event=t["event"],
                template=t["template"],
                active=True
            ))

    db.commit()
    logger.info("WhatsApp notification templates seeded successfully.")


def seed_indian_colleges(db: Session):
    """
    Seeds a representative list of top Indian colleges for MBBS, Nursing, Engineering, and Management.
    """
    from ..models import IndianCollege

    if db.query(IndianCollege).count() > 0:
        return

    logger.info("Seeding top Indian colleges database...")
    colleges = [
        # MBBS
        {
            "name": "All India Institute of Medical Sciences (AIIMS)",
            "location": "Ansari Nagar, New Delhi",
            "state": "Delhi",
            "city": "New Delhi",
            "course": "MBBS",
            "specializations": "General Medicine, Surgery, Pediatrics, Cardiology, Neurology",
            "neet_required": True,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": "$22,000 USD / year",
            "international_fee_structure": "$25,000 USD / year",
            "hostel_available": True,
            "website": "https://www.aiims.edu",
            "status": "Active"
        },
        {
            "name": "Christian Medical College (CMC)",
            "location": "Ida Scudder Road, Vellore",
            "state": "Tamil Nadu",
            "city": "Vellore",
            "course": "MBBS",
            "specializations": "General Medicine, Surgery, Orthopedics, Ophthalmology",
            "neet_required": True,
            "dasa_eligible": True,
            "ciwg_eligible": True,
            "nri_fee_structure": "$18,000 USD / year",
            "international_fee_structure": "$20,000 USD / year",
            "hostel_available": True,
            "website": "https://www.cmch-vellore.edu",
            "status": "Active"
        },
        {
            "name": "Armed Forces Medical College (AFMC)",
            "location": "Wanowrie, Pune",
            "state": "Maharashtra",
            "city": "Pune",
            "course": "MBBS",
            "specializations": "General Medicine, Military Medicine, Surgery",
            "neet_required": True,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": None,
            "international_fee_structure": None,
            "hostel_available": True,
            "website": "https://www.afmc.nic.in",
            "status": "Active"
        },
        {
            "name": "Kasturba Medical College (KMC)",
            "location": "Madhav Nagar, Manipal",
            "state": "Karnataka",
            "city": "Manipal",
            "course": "MBBS",
            "specializations": "General Medicine, Surgery, Pediatrics, Dermatology",
            "neet_required": True,
            "dasa_eligible": True,
            "ciwg_eligible": True,
            "nri_fee_structure": "$24,000 USD / year",
            "international_fee_structure": "$26,000 USD / year",
            "hostel_available": True,
            "website": "https://www.manipal.edu",
            "status": "Active"
        },
        # Nursing
        {
            "name": "AIIMS College of Nursing",
            "location": "Ansari Nagar, New Delhi",
            "state": "Delhi",
            "city": "New Delhi",
            "course": "Nursing",
            "specializations": "B.Sc. Nursing, M.Sc. Psychiatric Nursing, M.Sc. Pediatric Nursing",
            "neet_required": False,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": "$4,000 USD / year",
            "international_fee_structure": "$5,000 USD / year",
            "hostel_available": True,
            "website": "https://www.aiims.edu",
            "status": "Active"
        },
        {
            "name": "CMC College of Nursing",
            "location": "Kagithapattarai, Vellore",
            "state": "Tamil Nadu",
            "city": "Vellore",
            "course": "Nursing",
            "specializations": "B.Sc. Nursing, M.Sc. Medical Surgical Nursing",
            "neet_required": False,
            "dasa_eligible": True,
            "ciwg_eligible": False,
            "nri_fee_structure": "$3,500 USD / year",
            "international_fee_structure": "$4,000 USD / year",
            "hostel_available": True,
            "website": "https://www.cmch-vellore.edu",
            "status": "Active"
        },
        # Engineering
        {
            "name": "Indian Institute of Technology Bombay (IITB)",
            "location": "Powai, Mumbai",
            "state": "Maharashtra",
            "city": "Mumbai",
            "course": "Engineering",
            "specializations": "Computer Science, Electrical, Mechanical, Aerospace, Chemical",
            "neet_required": False,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": "$8,000 USD / year",
            "international_fee_structure": "$10,000 USD / year",
            "hostel_available": True,
            "website": "https://www.iitb.ac.in",
            "status": "Active"
        },
        {
            "name": "National Institute of Technology (NIT) Trichy",
            "location": "Tanjore Main Road, Tiruchirappalli",
            "state": "Tamil Nadu",
            "city": "Tiruchirappalli",
            "course": "Engineering",
            "specializations": "Computer Science, Electronics & Communication, Mechanical, Civil",
            "neet_required": False,
            "dasa_eligible": True,
            "ciwg_eligible": True,
            "nri_fee_structure": "$8,000 USD / year",
            "international_fee_structure": "$9,500 USD / year",
            "hostel_available": True,
            "website": "https://www.nitt.edu",
            "status": "Active"
        },
        {
            "name": "BITS Pilani",
            "location": "Vidya Vihar, Pilani",
            "state": "Rajasthan",
            "city": "Pilani",
            "course": "Engineering",
            "specializations": "Computer Science, Electronics & Instrumentation, Mechanical, Chemical",
            "neet_required": False,
            "dasa_eligible": True,
            "ciwg_eligible": True,
            "nri_fee_structure": "$9,000 USD / year",
            "international_fee_structure": "$11,000 USD / year",
            "hostel_available": True,
            "website": "https://www.bits-pilani.ac.in",
            "status": "Active"
        },
        # Management
        {
            "name": "Indian Institute of Management Ahmedabad (IIMA)",
            "location": "Vastrapur, Ahmedabad",
            "state": "Gujarat",
            "city": "Ahmedabad",
            "course": "Management",
            "specializations": "Post Graduate Programme (PGP) in Management, PGP-FABM",
            "neet_required": False,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": "$35,000 USD / program",
            "international_fee_structure": "$40,000 USD / program",
            "hostel_available": True,
            "website": "https://www.iima.ac.in",
            "status": "Active"
        },
        {
            "name": "IIM Bangalore (IIMB)",
            "location": "Bannerghatta Road, Bangalore",
            "state": "Karnataka",
            "city": "Bangalore",
            "course": "Management",
            "specializations": "MBA, Post Graduate Programme in Business Analytics",
            "neet_required": False,
            "dasa_eligible": False,
            "ciwg_eligible": False,
            "nri_fee_structure": "$33,000 USD / program",
            "international_fee_structure": "$38,000 USD / program",
            "hostel_available": True,
            "website": "https://www.iimb.ac.in",
            "status": "Active"
        },
        {
            "name": "Symbiosis Institute of Business Management (SIBM)",
            "location": "Lavale, Pune",
            "state": "Maharashtra",
            "city": "Pune",
            "course": "Management",
            "specializations": "MBA in Marketing, Finance, HR, Operations",
            "neet_required": False,
            "dasa_eligible": True,
            "ciwg_eligible": False,
            "nri_fee_structure": "$15,000 USD / year",
            "international_fee_structure": "$18,000 USD / year",
            "hostel_available": True,
            "website": "https://www.sibmpune.edu.in",
            "status": "Active"
        }
    ]

    for col in colleges:
        db.add(IndianCollege(**col))
    db.commit()
    logger.info("Indian colleges seeded successfully.")


def seed_mbbs_universities(db: Session):
    """
    Seeds verified NMC-approved MBBS universities abroad (Georgia, Russia, Kazakhstan, etc.)
    """
    from ..models import MBBSUniversity

    if db.query(MBBSUniversity).count() > 0:
        return

    logger.info("Seeding top NMC-approved MBBS universities database...")
    unis = [
        {
            "name": "Tbilisi State Medical University",
            "country": "Georgia",
            "nmc_approved": True,
            "annual_fees": "$8,000 USD",
            "hostel_fees": "$1,200 USD",
            "living_cost": "$2,500 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "50% in Class 12 PCB (General), NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG, WFME",
            "status": "Active"
        },
        {
            "name": "Kazan Federal University",
            "country": "Russia",
            "nmc_approved": True,
            "annual_fees": "$6,000 USD",
            "hostel_fees": "$500 USD",
            "living_cost": "$1,800 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "50% in Class 12 PCB, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, UNESCO",
            "status": "Active"
        },
        {
            "name": "Kazakh National Medical University",
            "country": "Kazakhstan",
            "nmc_approved": True,
            "annual_fees": "$5,000 USD",
            "hostel_fees": "$600 USD",
            "living_cost": "$1,500 USD",
            "duration": 5,
            "language": "English",
            "eligibility": "50% in Class 12 PCB, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG",
            "status": "Active"
        },
        {
            "name": "Tashkent Medical Academy",
            "country": "Uzbekistan",
            "nmc_approved": True,
            "annual_fees": "$4,500 USD",
            "hostel_fees": "$600 USD",
            "living_cost": "$1,400 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "50% in Class 12 PCB, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG",
            "status": "Active"
        },
        {
            "name": "University of Perpetual Help System DALTA",
            "country": "Philippines",
            "nmc_approved": True,
            "annual_fees": "$5,500 USD",
            "hostel_fees": "$1,000 USD",
            "living_cost": "$2,000 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "50% in Class 12 PCB, NMAT and NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG, CHED",
            "status": "Active"
        },
        {
            "name": "Dhaka National Medical College",
            "country": "Bangladesh",
            "nmc_approved": True,
            "annual_fees": "$7,500 USD",
            "hostel_fees": "$1,000 USD",
            "living_cost": "$1,500 USD",
            "duration": 5,
            "language": "English",
            "eligibility": "GPA 7.0 combined in SSC and HSC (minimum GPA 3.5 in Biology), NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, BMDC",
            "status": "Active"
        },
        {
            "name": "Cairo University Faculty of Medicine",
            "country": "Egypt",
            "nmc_approved": True,
            "annual_fees": "$6,000 USD",
            "hostel_fees": "$1,200 USD",
            "living_cost": "$2,200 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "50% in Class 12 PCB, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG",
            "status": "Active"
        },
        {
            "name": "Carol Davila University of Medicine and Pharmacy",
            "country": "Romania",
            "nmc_approved": True,
            "annual_fees": "$8,500 USD",
            "hostel_fees": "$1,500 USD",
            "living_cost": "$3,000 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "High School Diploma with Biology and Chemistry credits, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG, COMS",
            "status": "Active"
        },
        {
            "name": "University of Belgrade Faculty of Medicine",
            "country": "Serbia",
            "nmc_approved": True,
            "annual_fees": "$9,000 USD",
            "hostel_fees": "$1,800 USD",
            "living_cost": "$3,500 USD",
            "duration": 6,
            "language": "English",
            "eligibility": "Class 12 PCB high marks, Entrance Test in Bio & Chem, NEET Qualified",
            "minimum_neet": 137,
            "recognition": "WHO, NMC, ECFMG",
            "status": "Active"
        }
    ]

    for u in unis:
        db.add(MBBSUniversity(**u))
    db.commit()
    logger.info("MBBS universities seeded successfully.")
