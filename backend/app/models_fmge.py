from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, JSON
from datetime import datetime
from .database import Base


class FMGESubject(Base):
    __tablename__ = "fmge_subjects"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)  # Pre-Clinical, Para-Clinical, Clinical
    weightage_qs = Column(Integer, default=15)
    total_qs = Column(Integer, default=0)
    high_yield_topics = Column(JSON, default=list)
    icon = Column(String(50), default="BookOpen")


class FMGEPricingPlan(Base):
    __tablename__ = "fmge_pricing_plans"
    __table_args__ = {"extend_existing": True}

    plan_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    price_inr = Column(Float, nullable=False, default=0.0)
    billing_cycle = Column(String(80), nullable=False)
    badge = Column(String(50), nullable=True)
    features = Column(JSON, default=list)
    limitations = Column(JSON, default=list)
    recommended = Column(Boolean, default=False)
    cta = Column(String(80), default="Choose Plan")


class FMGECoupon(Base):
    __tablename__ = "fmge_coupons"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    discount_percent = Column(Float, default=0.0)
    discount_flat_inr = Column(Float, default=0.0)
    description = Column(String(200), nullable=True)
    is_active = Column(Boolean, default=True)


class FMGETestimonial(Base):
    __tablename__ = "fmge_testimonials"
    __table_args__ = {"extend_existing": True}

    id = Column(String(50), primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    college = Column(String(200), nullable=False)
    score_before = Column(Integer, nullable=False)
    score_after = Column(Integer, nullable=False)
    fmge_attempt = Column(String(120), nullable=False)
    quote = Column(Text, nullable=False)
    avatar = Column(String(300), nullable=True)
    video_url = Column(String(300), nullable=True)


class FMGEBlogPost(Base):
    __tablename__ = "fmge_blog_posts"
    __table_args__ = {"extend_existing": True}

    slug = Column(String(180), primary_key=True, index=True)
    title = Column(String(250), nullable=False)
    category = Column(String(80), nullable=False)
    author = Column(String(150), nullable=False)
    published_at = Column(String(50), nullable=False)
    read_time = Column(String(50), nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    image = Column(String(350), nullable=True)


class FMGEContactLead(Base):
    __tablename__ = "fmge_contact_leads"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(80), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    target_exam_year = Column(String(20), nullable=True)
    medical_college = Column(String(200), nullable=True)
    country_of_study = Column(String(100), nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEUserProfile(Base):
    __tablename__ = "fmge_user_profiles"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    email = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    role = Column(String(50), default="student")  # student, faculty, institution_admin, platform_admin
    medical_college = Column(String(255), nullable=True)
    country_of_study = Column(String(100), nullable=True)
    graduation_year = Column(String(20), nullable=True)
    target_exam = Column(String(100), default="FMGE Dec 2026")
    study_status = Column(String(50), default="Intermediate")
    target_attempt = Column(String(100), default="Upcoming Exam")
    daily_study_hours = Column(String(50), default="2-4 Hours")
    weak_subjects = Column(JSON, default=list)
    strong_subjects = Column(JSON, default=list)
    preferred_study_mode = Column(String(100), default="AI Tutor & QBank")
    onboarding_completed = Column(Boolean, default=False)
    is_suspended = Column(Boolean, default=False)
    email_notifications = Column(Boolean, default=True)
    whatsapp_notifications = Column(Boolean, default=True)
    study_reminders = Column(Boolean, default=True)
    ai_notifications = Column(Boolean, default=True)
    quiet_hours_start = Column(String(20), default="22:00")
    quiet_hours_end = Column(String(20), default="06:00")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGEQuestion(Base):
    __tablename__ = "fmge_qbank_questions"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    subject_slug = Column(String(100), index=True, nullable=False)
    subject = Column(String(120), nullable=False)
    topic = Column(String(150), nullable=False)
    difficulty = Column(String(50), default="Medium")
    estimated_time_seconds = Column(Integer, default=60)
    marks = Column(Integer, default=1)
    is_ibq = Column(Boolean, default=False)
    image_url = Column(String(350), nullable=True)
    question_stem = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    correct_option = Column(Integer, nullable=False)
    explanation = Column(JSON, nullable=False)


class FMGEQuestionAttempt(Base):
    __tablename__ = "fmge_qbank_attempts"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    question_id = Column(Integer, index=True, nullable=False)
    subject = Column(String(120), nullable=False)
    topic = Column(String(150), nullable=True)
    selected_option = Column(Integer, nullable=False)
    correct_option = Column(Integer, nullable=False)
    is_correct = Column(Boolean, default=False)
    time_taken_seconds = Column(Integer, default=0)
    confidence_level = Column(String(30), default="Medium")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEQuestionReport(Base):
    __tablename__ = "fmge_question_reports"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    question_id = Column(Integer, nullable=False)
    issue_type = Column(String(80), nullable=False)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEMockTemplate(Base):
    __tablename__ = "fmge_mock_templates"
    __table_args__ = {"extend_existing": True}

    id = Column(String(80), primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    type = Column(String(80), nullable=False)
    total_questions = Column(Integer, nullable=False)
    duration_mins = Column(Integer, nullable=False)
    parts = Column(JSON, default=list)
    difficulty = Column(String(60), default="NBE Standard")
    pass_cutoff = Column(Integer, default=150)


class FMGEMockSession(Base):
    __tablename__ = "fmge_cbt_sessions"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    template_id = Column(String(80), nullable=True)
    title = Column(String(200), nullable=False)
    subjects = Column(JSON, default=list)
    total_questions = Column(Integer, default=30)
    duration_mins = Column(Integer, default=30)
    question_ids = Column(JSON, default=list)
    answers = Column(JSON, default=dict)
    time_remaining_seconds = Column(Integer, default=1800)
    time_taken_seconds = Column(Integer, default=0)
    status = Column(String(40), default="in_progress")  # in_progress, completed
    correct_count = Column(Integer, default=0)
    calculated_score = Column(Integer, default=0)
    max_marks = Column(Integer, default=300)
    pass_cutoff = Column(Integer, default=150)
    passed = Column(Boolean, default=False)
    subject_breakdown = Column(JSON, default=dict)
    ai_feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)


class FMGEStudyPlan(Base):
    __tablename__ = "fmge_study_plans"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    mode = Column(String(80), default="Standard 120-Day")
    target_exam_date = Column(String(50), nullable=False)
    daily_hours_target = Column(Float, default=4.0)
    weak_subjects = Column(JSON, default=list)
    roadmap = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGEPlannerTask(Base):
    __tablename__ = "fmge_planner_tasks"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    plan_id = Column(String(100), index=True, nullable=True)
    user_id = Column(String(100), index=True, nullable=False)
    subject = Column(String(120), nullable=False)
    title = Column(String(220), nullable=False)
    details = Column(Text, nullable=True)
    estimated_mins = Column(Integer, default=30)
    priority = Column(String(30), default="Medium")
    task_type = Column(String(50), default="study")
    scheduled_date = Column(String(30), nullable=False)
    completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)


class FMGEPlannerGoal(Base):
    __tablename__ = "fmge_planner_goals"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    title = Column(String(220), nullable=False)
    target_value = Column(String(80), nullable=False)
    current_value = Column(String(80), default="0")
    deadline = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEClinicalCase(Base):
    __tablename__ = "fmge_clinical_case_catalog"
    __table_args__ = {"extend_existing": True}

    id = Column(String(80), primary_key=True, index=True)
    title = Column(String(250), nullable=False)
    subject = Column(String(120), nullable=False)
    organ_system = Column(String(120), nullable=False)
    difficulty = Column(String(60), default="Intermediate")
    is_emergency = Column(Boolean, default=False)
    patient = Column(JSON, nullable=False)
    chief_complaint = Column(Text, nullable=False)
    vitals = Column(JSON, nullable=False)
    exam_findings = Column(JSON, nullable=False)
    lab_reports = Column(JSON, nullable=False)
    diagnostic_options = Column(JSON, default=list)
    correct_diagnosis = Column(String(250), nullable=False)
    learning_points = Column(JSON, default=list)
    high_yield_tag = Column(String(100), nullable=True)


class FMGEClinicalSession(Base):
    __tablename__ = "fmge_clinical_sessions"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    case_id = Column(String(80), nullable=False)
    chat_history = Column(JSON, default=list)
    examined_systems = Column(JSON, default=list)
    ordered_investigations = Column(JSON, default=list)
    primary_diagnosis = Column(String(250), nullable=True)
    treatment_plan = Column(Text, nullable=True)
    score = Column(Float, default=0.0)
    evaluation_json = Column(JSON, nullable=True)
    status = Column(String(40), default="active")  # active, completed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class FMGEImageCase(Base):
    __tablename__ = "fmge_image_cases"
    __table_args__ = {"extend_existing": True}

    id = Column(String(80), primary_key=True, index=True)
    lab_id = Column(String(80), index=True, nullable=False)
    title = Column(String(250), nullable=False)
    domain = Column(String(100), nullable=False)
    modality = Column(String(120), nullable=False)
    image_url = Column(String(350), nullable=False)
    dicom_tags = Column(JSON, default=dict)
    visual_findings = Column(JSON, default=dict)
    target_box = Column(JSON, default=dict)


class FMGEImageAnnotation(Base):
    __tablename__ = "fmge_image_annotations"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    image_id = Column(String(80), index=True, nullable=False)
    annotation_box = Column(JSON, nullable=False)
    label = Column(String(120), nullable=False)
    accuracy_pct = Column(Float, default=0.0)
    feedback = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGETutorConversation(Base):
    __tablename__ = "fmge_tutor_conversations"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    title = Column(String(250), nullable=False)
    mode = Column(String(80), default="Professor Mode")
    subject = Column(String(120), default="General Medicine")
    messages = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGENote(Base):
    __tablename__ = "fmge_notes"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    title = Column(String(220), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(JSON, default=list)
    subject = Column(String(120), default="General Medicine")
    is_pinned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGEBookmark(Base):
    __tablename__ = "fmge_user_bookmarks"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    item_id = Column(String(100), nullable=False)
    item_type = Column(String(50), default="question")
    title = Column(String(250), nullable=False)
    subject = Column(String(120), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGECertificate(Base):
    __tablename__ = "fmge_certificates"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    title = Column(String(220), nullable=False)
    issuer = Column(String(200), default="FMGE AI Academic Council")
    student_name = Column(String(200), nullable=False)
    issue_date = Column(String(50), nullable=False)
    status = Column(String(60), default="Verified & Active")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGENotification(Base):
    __tablename__ = "fmge_notifications"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    category = Column(String(80), nullable=False)
    priority = Column(String(30), default="MEDIUM")
    title = Column(String(220), nullable=False)
    body = Column(Text, nullable=False)
    action_url = Column(String(250), nullable=True)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGESubscription(Base):
    __tablename__ = "fmge_subscriptions"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), unique=True, index=True, nullable=False)
    plan_id = Column(String(50), default="free")
    status = Column(String(40), default="ACTIVE")
    billing_cycle = Column(String(40), default="monthly")
    wallet_credits_inr = Column(Float, default=0.0)
    auto_renew = Column(Boolean, default=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)


class FMGETransaction(Base):
    __tablename__ = "fmge_transactions"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(120), unique=True, index=True, nullable=False)
    payment_id = Column(String(120), nullable=True)
    signature = Column(String(250), nullable=True)
    invoice_id = Column(String(100), nullable=True)
    user_id = Column(String(100), index=True, nullable=False)
    plan_id = Column(String(50), nullable=False)
    base_amount = Column(Float, nullable=False)
    discount = Column(Float, default=0.0)
    gst_amount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")
    status = Column(String(40), default="created")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGERefundRequest(Base):
    __tablename__ = "fmge_refund_requests"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    payment_id = Column(String(120), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(50), default="PENDING_REVIEW")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEInstitution(Base):
    __tablename__ = "fmge_institutions"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    name = Column(String(220), nullable=False)
    country = Column(String(100), nullable=False)
    owner_user_id = Column(String(100), index=True, nullable=False)
    departments = Column(JSON, default=list)
    total_seats = Column(Integer, default=100)
    used_seats = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEBatch(Base):
    __tablename__ = "fmge_batches"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    institution_id = Column(String(100), index=True, nullable=False)
    name = Column(String(200), nullable=False)
    enrollment_code = Column(String(80), unique=True, index=True, nullable=False)
    department = Column(String(150), nullable=False)
    start_date = Column(String(40), nullable=False)
    end_date = Column(String(40), nullable=False)
    max_students = Column(Integer, default=150)
    faculty_lead = Column(String(150), nullable=True)
    status = Column(String(40), default="Active")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEFacultyMember(Base):
    __tablename__ = "fmge_faculty_members"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    institution_id = Column(String(100), index=True, nullable=False)
    user_id = Column(String(100), index=True, nullable=False)
    name = Column(String(180), nullable=False)
    designation = Column(String(150), default="Faculty")
    department = Column(String(150), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEAssignment(Base):
    __tablename__ = "fmge_assignments"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    institution_id = Column(String(100), index=True, nullable=False)
    batch_id = Column(String(100), index=True, nullable=False)
    title = Column(String(220), nullable=False)
    assignment_type = Column(String(80), nullable=False)
    due_date = Column(String(40), nullable=False)
    instructions = Column(Text, nullable=False)
    status = Column(String(40), default="Published to Batch")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEInstitutionStudent(Base):
    __tablename__ = "fmge_institution_students"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    institution_id = Column(String(100), index=True, nullable=False)
    batch_id = Column(String(100), index=True, nullable=False)
    user_id = Column(String(100), index=True, nullable=True)
    student_name = Column(String(180), nullable=False)
    email = Column(String(200), nullable=False)
    status = Column(String(40), default="Active")
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEAdminAIConfig(Base):
    __tablename__ = "fmge_admin_ai_configs"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(100), nullable=False)
    primary_model = Column(String(120), nullable=False)
    fallback_model = Column(String(120), nullable=True)
    temperature = Column(Float, default=0.2)
    max_output_tokens = Column(Integer, default=4096)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGEAdminFeatureFlag(Base):
    __tablename__ = "fmge_admin_feature_flags"
    __table_args__ = {"extend_existing": True}

    key = Column(String(100), primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    enabled = Column(Boolean, default=True)
    environment = Column(String(60), default="Production")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FMGEAuditLog(Base):
    __tablename__ = "fmge_audit_logs"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    admin_user_id = Column(String(100), index=True, nullable=False)
    action = Column(String(250), nullable=False)
    target_entity = Column(String(150), nullable=True)
    ip_address = Column(String(60), default="unknown")
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class FMGEDeviceSession(Base):
    __tablename__ = "fmge_device_sessions"
    __table_args__ = {"extend_existing": True}

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), index=True, nullable=False)
    device = Column(String(150), nullable=False)
    ip_address = Column(String(60), nullable=False)
    location = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True)
    last_active = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
