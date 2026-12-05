from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class AdminUser(UserMixin):
    # Admin user authenticated against .env credentials (not stored in DB)
    def __init__(self, username):
        self.id = username
        self.username = username


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)
    tech_stack = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=False)
    live_url = db.Column(db.String(500), nullable=True)
    github_url = db.Column(db.String(500), nullable=True)
    image_filename = db.Column(db.String(300), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    @property
    def tech_list(self):
        if not self.tech_stack:
            return []
        return [tag.strip() for tag in self.tech_stack.split(",") if tag.strip()]

    @property
    def description_bullets(self):
        if not self.description:
            return []
        bullets = []
        for line in self.description.splitlines():
            clean = line.strip().lstrip("•-*").strip()
            if clean:
                bullets.append(clean)
        return bullets

    @property
    def image_static_path(self):
        # Built-in default SVGs start with "img/"; user uploads live under "uploads/"
        if not self.image_filename:
            return "img/project-placeholder.svg"
        if self.image_filename.startswith("img/"):
            return self.image_filename
        return f"uploads/{self.image_filename}"


class SiteSetting(db.Model):
    __tablename__ = "site_settings"

    key = db.Column(db.String(100), primary_key=True)
    value = db.Column(db.String(500), nullable=True)


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(200), nullable=True)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def get_setting(key, default=None):
    row = db.session.get(SiteSetting, key)
    if row and row.value:
        return row.value
    return default


def set_setting(key, value):
    row = db.session.get(SiteSetting, key)
    if row:
        row.value = value
    else:
        db.session.add(SiteSetting(key=key, value=value))
    db.session.commit()


def seed_initial_data():
    # Only seed once so intentionally deleted projects do not reappear on restart
    seeded = db.session.get(SiteSetting, "initial_seed_complete")
    if seeded and seeded.value == "true":
        return

    if Project.query.count() == 0:
        starter_projects = [
            Project(
                title="Smart Traffic Management System",
                subtitle="Smart India Hackathon – Team Captain | Aug 2025 – Dec 2025",
                tech_stack="Python, OpenCV, TensorFlow, Machine Learning, Computer Vision",
                description=(
                    "Built a predictive computer vision model using Python (OpenCV, TensorFlow) "
                    "to identify and track vehicles from live feeds with 94% inference accuracy.\n"
                    "Integrated machine learning algorithms for real-time traffic flow analysis "
                    "and congestion reduction."
                ),
                image_filename="img/project-traffic.svg",
                display_order=1,
            ),
            Project(
                title="Student Hostel Management System (GoPass)",
                subtitle="Full-Stack Web Platform",
                tech_stack="HTML5, CSS3, JavaScript, Python, Flask, Supabase, Vercel",
                description=(
                    "Architected and deployed a full-stack hostel management platform using HTML5, "
                    "CSS3, JavaScript, and Python (Flask) to completely digitalize student leave "
                    "letter and gate-pass permissions.\n"
                    "Integrated with Supabase for cloud database persistence and deployed on Vercel "
                    "for fast, reliable institutional access."
                ),
                image_filename="img/project-gopass.svg",
                display_order=2,
            ),
            Project(
                title="Interactive Educational Technology & Games",
                subtitle="Full-Stack EdTech Platform",
                tech_stack="Python, Flask, JavaScript, Tailwind CSS, SQLite",
                description=(
                    "Engineered dynamic web-based educational platforms using Python (Flask), "
                    "JavaScript, Tailwind CSS, and SQLite.\n"
                    "Featured a 25-stage 'Math Marathon' matrix alongside multi-level Chemistry "
                    "and English grammar modules with real-time score tracking."
                ),
                image_filename="img/project-edtech.svg",
                display_order=3,
            ),
        ]
        db.session.add_all(starter_projects)

    if not db.session.get(SiteSetting, "profile_image"):
        db.session.add(SiteSetting(key="profile_image", value="img/profile-avatar.svg"))

    db.session.add(SiteSetting(key="initial_seed_complete", value="true"))
    db.session.commit()
