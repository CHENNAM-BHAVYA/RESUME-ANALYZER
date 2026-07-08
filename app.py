import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import json

from config import Config, allowed_file
from models import db, User, Job, Resume, ResumeScore
from parser import extract_text, parse_contact_info, parse_skills, parse_experience_years, parse_education, evaluate_resume

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Public & Auth Routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'recruiter':
            return redirect(url_for('recruiter_dashboard'))
        else:
            return redirect(url_for('candidate_dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        if not name or not email or not password or not role:
            flash('All fields are required!', 'danger')
            return redirect(url_for('register'))
            
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email address already registered!', 'danger')
            return redirect(url_for('register'))
            
        # Create new user
        hashed_password = generate_password_hash(password, method='scrypt')
        new_user = User(name=name, email=email, password=hashed_password, role=role)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password, password):
            flash('Invalid email or password!', 'danger')
            return redirect(url_for('login'))
            
        login_user(user)
        flash('Welcome back!', 'success')
        return redirect(url_for('index'))
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))

# --- Recruiter Routes ---

@app.route('/recruiter/dashboard')
@login_required
def recruiter_dashboard():
    if current_user.role != 'recruiter':
        flash('Access denied. Recruiter role required.', 'danger')
        return redirect(url_for('index'))
        
    jobs = Job.query.filter_by(recruiter_id=current_user.id).order_by(Job.created_at.desc()).all()
    
    # Calculate recruiter metrics
    total_jobs = len(jobs)
    total_resumes = 0
    shortlisted = 0
    total_score_sum = 0
    score_count = 0
    
    # Stats for pie chart
    excellent = 0 # >80
    good = 0      # 60-80
    average = 0   # 40-60
    low = 0       # <40
    
    for job in jobs:
        # Calculate average match score for this job post
        job_scores = ResumeScore.query.filter_by(job_id=job.id).all()
        total_resumes += len(job_scores)
        
        if job_scores:
            job.avg_score = round(sum(s.overall_score for s in job_scores) / len(job_scores), 1)
        else:
            job.avg_score = 0
            
        for score in job_scores:
            total_score_sum += score.overall_score
            score_count += 1
            if score.status == 'Shortlisted':
                shortlisted += 1
                
            if score.overall_score >= 80:
                excellent += 1
            elif score.overall_score >= 60:
                good += 1
            elif score.overall_score >= 40:
                average += 1
            else:
                low += 1
                
    avg_score = round(total_score_sum / score_count, 1) if score_count > 0 else 0.0
    
    stats = {
        'total_jobs': total_jobs,
        'total_resumes': total_resumes,
        'shortlisted': shortlisted,
        'avg_score': avg_score,
        'excellent': excellent,
        'good': good,
        'average': average,
        'low': low
    }
    
    return render_template('recruiter_dashboard.html', jobs=jobs, stats=stats)

@app.route('/jobs/new', methods=['GET', 'POST'])
@login_required
def post_job():
    if current_user.role != 'recruiter':
        flash('Access denied. Recruiter role required.', 'danger')
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        required_skills = request.form.get('required_skills')
        experience_years = request.form.get('experience_years')
        education = request.form.get('education')
        description = request.form.get('description')
        
        if not title or not required_skills or not description:
            flash('Title, Skills, and Description are required!', 'danger')
            return redirect(url_for('post_job'))
            
        try:
            exp_yrs = int(experience_years) if experience_years else 0
        except ValueError:
            exp_yrs = 0
            
        new_job = Job(
            title=title,
            required_skills=required_skills,
            experience_years=exp_yrs,
            education=education,
            description=description,
            recruiter_id=current_user.id
        )
        
        db.session.add(new_job)
        db.session.commit()
        
        # PROACTIVE RECALCULATION: Check if there are existing resumes in system
        # and automatically screen/score them against this newly posted job
        all_resumes = Resume.query.all()
        for res in all_resumes:
            try:
                # read text
                text = extract_text(res.file_path)
                eval_res = evaluate_resume(text, new_job)
                
                score_record = ResumeScore(
                    resume_id=res.id,
                    job_id=new_job.id,
                    overall_score=eval_res['overall_score'],
                    skill_score=eval_res['skill_score'],
                    experience_score=eval_res['experience_score'],
                    tfidf_score=eval_res['tfidf_score']
                )
                score_record.set_details_dict(eval_res['match_details'])
                db.session.add(score_record)
            except Exception as e:
                print(f"Error screening resume {res.id} for new job {new_job.id}: {e}")
                
        db.session.commit()
        
        flash('Job requirement posted successfully and existing candidates scored!', 'success')
        return redirect(url_for('recruiter_dashboard'))
        
    return render_template('post_job.html')

@app.route('/jobs/<int:job_id>')
@login_required
def job_detail(job_id):
    if current_user.role != 'recruiter':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
        
    job = Job.query.get_or_450(job_id) if hasattr(Job.query, 'get_or_450') else Job.query.get_or_404(job_id)
    
    # Restrict to owner recruiter
    if job.recruiter_id != current_user.id:
        flash('Access denied to this job profile.', 'danger')
        return redirect(url_for('recruiter_dashboard'))
        
    # Get scores sorted by overall_score descending
    scores = ResumeScore.query.filter_by(job_id=job.id).order_by(ResumeScore.overall_score.desc()).all()
    
    return render_template('job_detail.html', job=job, scores=scores)

@app.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
def delete_job(job_id):
    if current_user.role != 'recruiter':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
        
    job = Job.query.get_or_404(job_id)
    if job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('recruiter_dashboard'))
        
    db.session.delete(job)
    db.session.commit()
    flash('Job opening deleted successfully.', 'success')
    return redirect(url_for('recruiter_dashboard'))

@app.route('/scores/<int:score_id>/status', methods=['POST'])
@login_required
def update_status(score_id):
    score = ResumeScore.query.get_or_404(score_id)
    # Check authorization (only recruiter of that job can change status)
    if current_user.role != 'recruiter' or score.job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
        
    new_status = request.form.get('status')
    if new_status in ['Applied', 'Shortlisted', 'Rejected', 'Interview']:
        score.status = new_status
        db.session.commit()
        flash(f"Candidate marked as {new_status}!", 'success')
    else:
        flash('Invalid status operation.', 'danger')
        
    return redirect(url_for('job_detail', job_id=score.job_id))

# --- Candidate Routes ---

@app.route('/candidate/dashboard')
@login_required
def candidate_dashboard():
    if current_user.role != 'candidate':
        flash('Access denied. Candidate role required.', 'danger')
        return redirect(url_for('index'))
        
    # Find candidate's uploaded resume (take the latest one)
    resume = Resume.query.filter_by(candidate_id=current_user.id).order_by(Resume.uploaded_at.desc()).first()
    
    # Get all active jobs
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    
    # Map candidate scores to jobs
    matches = {}
    if resume:
        scores = ResumeScore.query.filter_by(resume_id=resume.id).all()
        matches = {s.job_id: s for s in scores}
        
    return render_template('candidate_dashboard.html', resume=resume, jobs=jobs, matches=matches)

@app.route('/candidate/upload', methods=['POST'])
@login_required
def upload_resume():
    if current_user.role != 'candidate':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
        
    if 'resume' not in request.files:
        flash('No file part selected!', 'danger')
        return redirect(url_for('candidate_dashboard'))
        
    file = request.files['resume']
    if file.filename == '':
        flash('No selected file!', 'danger')
        return redirect(url_for('candidate_dashboard'))
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Prefix filename with user ID to avoid name collisions
        unique_filename = f"user_{current_user.id}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        try:
            file.save(file_path)
            
            # Read and Parse Resume
            text = extract_text(file_path)
            if not text.strip():
                flash('Successfully uploaded, but could not extract readable text from this file format.', 'warning')
                
            parsed_name, parsed_email, parsed_phone = parse_contact_info(text)
            extracted_skills = parse_skills(text)
            exp_years = parse_experience_years(text)
            edu_level = parse_education(text)
            
            # If candidate already has a resume, update it, else create new
            resume = Resume.query.filter_by(candidate_id=current_user.id).first()
            if resume:
                # Delete old file if it exists and is different
                if resume.file_path != file_path and os.path.exists(resume.file_path):
                    try:
                        os.remove(resume.file_path)
                    except OSError:
                        pass
                resume.filename = unique_filename
                resume.file_path = file_path
                resume.uploaded_at = db.func.current_timestamp()
            else:
                resume = Resume(candidate_id=current_user.id, filename=unique_filename, file_path=file_path)
                db.session.add(resume)
                
            resume.parsed_name = parsed_name if parsed_name else current_user.name
            resume.parsed_email = parsed_email if parsed_email else current_user.email
            resume.parsed_phone = parsed_phone
            resume.parsed_skills = ",".join(extracted_skills)
            resume.parsed_experience = str(exp_years)
            resume.parsed_education = edu_level
            
            db.session.commit()
            
            # AUTO RECALCULATE MATCHES: evaluate this updated resume against all posted jobs
            all_jobs = Job.query.all()
            for job in all_jobs:
                try:
                    eval_res = evaluate_resume(text, job)
                    
                    # Check if score record already exists
                    score_rec = ResumeScore.query.filter_by(resume_id=resume.id, job_id=job.id).first()
                    if not score_rec:
                        score_rec = ResumeScore(resume_id=resume.id, job_id=job.id)
                        db.session.add(score_rec)
                        
                    score_rec.overall_score = eval_res['overall_score']
                    score_rec.skill_score = eval_res['skill_score']
                    score_rec.experience_score = eval_res['experience_score']
                    score_rec.tfidf_score = eval_res['tfidf_score']
                    score_rec.set_details_dict(eval_res['match_details'])
                except Exception as ex:
                    print(f"Error calculating score for job {job.id}: {ex}")
                    
            db.session.commit()
            
            flash('Resume uploaded and processed successfully! Profile matching updated.', 'success')
            
        except Exception as e:
            flash(f"An error occurred while saving the file: {e}", 'danger')
            
        return redirect(url_for('candidate_dashboard'))
    else:
        flash('Invalid file format. Please upload a .pdf or .docx document.', 'danger')
        return redirect(url_for('candidate_dashboard'))

@app.route('/jobs/<int:job_id>/match', methods=['POST'])
@login_required
def manual_match(job_id):
    if current_user.role != 'candidate':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
        
    resume = Resume.query.filter_by(candidate_id=current_user.id).order_by(Resume.uploaded_at.desc()).first()
    if not resume:
        flash('Please upload your resume first!', 'danger')
        return redirect(url_for('candidate_dashboard'))
        
    job = Job.query.get_or_404(job_id)
    
    try:
        text = extract_text(resume.file_path)
        eval_res = evaluate_resume(text, job)
        
        score_rec = ResumeScore.query.filter_by(resume_id=resume.id, job_id=job.id).first()
        if not score_rec:
            score_rec = ResumeScore(resume_id=resume.id, job_id=job.id)
            db.session.add(score_rec)
            
        score_rec.overall_score = eval_res['overall_score']
        score_rec.skill_score = eval_res['skill_score']
        score_rec.experience_score = eval_res['experience_score']
        score_rec.tfidf_score = eval_res['tfidf_score']
        score_rec.set_details_dict(eval_res['match_details'])
        score_rec.status = 'Applied'
        
        db.session.commit()
        flash(f"Successfully matched and applied for {job.title}! Match Score: {eval_res['overall_score']}%", 'success')
    except Exception as e:
        flash(f"Error performing evaluations: {e}", 'danger')
        
    return redirect(url_for('candidate_dashboard'))

# --- Helper Routes ---

@app.route('/uploads/<filename>')
@login_required
def serve_upload(filename):
    # Only allow recruiter to view resumes or candidate to view their own resume
    # Quick authorization check
    is_authorized = False
    
    if current_user.role == 'recruiter':
        is_authorized = True
    else:
        # Candidate can only view their own resume file
        resume = Resume.query.filter_by(candidate_id=current_user.id).first()
        if resume and resume.filename == filename:
            is_authorized = True
            
    if not is_authorized:
        flash('Access denied to this resource.', 'danger')
        return redirect(url_for('index'))
        
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --- App Context Startup Database tables creation ---

with app.app_context():
    db.create_all()
    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

if __name__ == '__main__':
    app.run(debug=True)
