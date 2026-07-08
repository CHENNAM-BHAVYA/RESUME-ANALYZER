from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
import json

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'recruiter' or 'candidate'
    
    # Relationships
    resumes = db.relationship('Resume', backref='candidate', lazy=True)
    jobs_posted = db.relationship('Job', backref='recruiter', lazy=True)

    def __repr__(self):
        return f"<User {self.name} - {self.role}>"

class Job(db.Model):
    __tablename__ = 'jobs'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.Text, nullable=False)  # Comma-separated list
    experience_years = db.Column(db.Integer, default=0)    # Min years required
    education = db.Column(db.String(150), default='Any')   # Preferred education degree
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    recruiter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Relationships
    scores = db.relationship('ResumeScore', backref='job', cascade="all, delete-orphan", lazy=True)

    def get_skills_list(self):
        return [skill.strip().lower() for skill in self.required_skills.split(',') if skill.strip()]

    def __repr__(self):
        return f"<Job {self.title}>"

class Resume(db.Model):
    __tablename__ = 'resumes'
    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(150), nullable=False)
    file_path = db.Column(db.String(300), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Extracted data
    parsed_name = db.Column(db.String(150))
    parsed_email = db.Column(db.String(150))
    parsed_phone = db.Column(db.String(50))
    parsed_skills = db.Column(db.Text)      # Comma-separated list of extracted skills
    parsed_experience = db.Column(db.Text)  # Extracted experience text or summary
    parsed_education = db.Column(db.Text)   # Extracted education text or summary
    
    # Relationships
    scores = db.relationship('ResumeScore', backref='resume', cascade="all, delete-orphan", lazy=True)

    def get_skills_list(self):
        if not self.parsed_skills:
            return []
        return [skill.strip().lower() for skill in self.parsed_skills.split(',') if skill.strip()]

    def __repr__(self):
        return f"<Resume {self.filename}>"

class ResumeScore(db.Model):
    __tablename__ = 'resume_scores'
    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    
    overall_score = db.Column(db.Float, nullable=False)
    skill_score = db.Column(db.Float, nullable=False)
    experience_score = db.Column(db.Float, nullable=False)
    tfidf_score = db.Column(db.Float, nullable=False)
    
    match_details = db.Column(db.Text)  # JSON stored as text
    status = db.Column(db.String(50), default='Applied')  # 'Applied', 'Shortlisted', 'Rejected', 'Interview'
    scored_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_details_dict(self):
        if not self.match_details:
            return {}
        try:
            return json.loads(self.match_details)
        except Exception:
            return {}

    def set_details_dict(self, data):
        self.match_details = json.dumps(data)

    def __repr__(self):
        return f"<ResumeScore Resume {self.resume_id} - Job {self.job_id} = {self.overall_score}%>"
