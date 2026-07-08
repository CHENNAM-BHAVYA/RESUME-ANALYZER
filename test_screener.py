from app import app
from models import db, Job
from parser import extract_text, evaluate_resume
import os

def test_engine():
    print("=" * 70)
    print("TESTING ADVANCED RESUME ANALYZER ENGINE (JOBSCAN / RESUME WORDED STYLE)")
    print("=" * 70)
    
    resume_filename = "Rahul_Resume.docx"
    if not os.path.exists(resume_filename):
        print(f"Error: {resume_filename} not found. Please run create_test_resume.py first.")
        return
        
    # Extract text from the Word resume document
    print(f"Reading file: {resume_filename}...")
    resume_text = extract_text(resume_filename)
    print(f"Successfully extracted {len(resume_text)} characters of text.")
    print("-" * 70)
    
    with app.app_context():
        # Get all seeded jobs
        jobs = Job.query.all()
        if not jobs:
            print("Error: No jobs found in the database. Please run seed.py first.")
            return
            
        print(f"Found {len(jobs)} jobs in the database. Running advanced audits...\n")
        
        for job in jobs:
            print(f"Evaluating Candidate 'Rahul Kumar' against Job: '{job.title}'")
            print(f"Target Requirements: Exp: {job.experience_years}+ Yrs | Degree: {job.education} | Skills: {job.required_skills}")
            print("-" * 50)
            
            # Evaluate using parser
            result = evaluate_resume(resume_text, job)
            details = result['match_details']
            
            print(f"OVERALL ATS SCORE: {result['overall_score']}% MATCH")
            print(f"  ├─ Skill Alignment Score (40%): {result['skill_score']}%")
            print(f"  ├─ ATS Formatting Score (20%): {result['ats_score']}%")
            print(f"  ├─ Experience & Title Score (20%): {result['experience_score']}%")
            print(f"  └─ Readability & Semantic Score (20%): {result['semantic_score']}%")
            
            print(f"\n[1] ATS Formatting Checklist:")
            print(f"  * Contact Email Found: {'✓ Yes' if details['email_found'] else '✗ No'}")
            print(f"  * Contact Phone Found: {'✓ Yes' if details['phone_found'] else '✗ No'}")
            print(f"  * LinkedIn Profile Found: {'✓ Yes' if details['linkedin_found'] else '✗ No'}")
            print(f"  * Headings Audited: {len(details['sections_found'])}/4 Found")
            print(f"    - Present: {', '.join(details['sections_found'])}")
            print(f"    - Missing: {', '.join(details['sections_missing'])}")
            
            print(f"\n[2] Skills Core Checklist:")
            print(f"  * Hard/Technical Skills Matched: {', '.join(details['matched_hard_skills'])}")
            print(f"  * Hard/Technical Skills Missing: {', '.join(details['missing_hard_skills'])}")
            print(f"  * Soft/Operational Skills Matched: {', '.join(details['matched_soft_skills'])}")
            print(f"  * Soft/Operational Skills Missing: {', '.join(details['missing_soft_skills'])}")
            
            print(f"\n[3] Experience & Job Fit:")
            print(f"  * Extracted Timeline Experience: {details['extracted_experience']} Yrs")
            print(f"  * Job Title Words Found in Resume: {'✓ Yes' if details['job_title_matched'] else '✗ No'}")
            
            print(f"\n[4] Readability & Impact Metrics:")
            print(f"  * Resume Word Count: {details['word_count']} words (Optimal: 400-1000)")
            print(f"  * Action/Executive Verbs Used: {len(details['action_verbs_found'])} found")
            print(f"    - Verbs List: {', '.join(details['action_verbs_found'])}")
            
            print("=" * 70)

if __name__ == "__main__":
    test_engine()
