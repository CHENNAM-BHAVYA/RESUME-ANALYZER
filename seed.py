import os
from werkzeug.security import generate_password_hash
from app import app
from models import db, User, Job

def seed_database():
    print("Starting database seeding...")
    with app.app_context():
        # Clean current database tables
        db.drop_all()
        db.create_all()
        print("Database schema dropped and re-created.")

        # Create Recruiter
        recruiter = User(
            name="HR Manager (Ch Bhavya)",
            email="recruiter@example.com",
            password=generate_password_hash("recruiter123", method='scrypt'),
            role="recruiter"
        )
        db.session.add(recruiter)

        # Create Candidate
        candidate = User(
            name="Rahul Kumar",
            email="candidate@example.com",
            password=generate_password_hash("candidate123", method='scrypt'),
            role="candidate"
        )
        db.session.add(candidate)
        
        # Flush to get recruiter ID
        db.session.commit()
        print("Added Recruiter and Candidate accounts.")

        # Create Job Posts
        job_ml = Job(
            title="Python Machine Learning Engineer",
            description="We are seeking a talented Python ML Engineer to design and deploy predictive models. The role involves processing large datasets, training scikit-learn and tensorflow models, writing efficient SQL queries, and utilizing pandas/numpy for exploratory data analysis. Knowledge of Git, Docker, and REST API deployment is a major plus.",
            required_skills="python, machine learning, scikit-learn, pandas, numpy, sql, git, docker",
            experience_years=2,
            education="Bachelor",
            recruiter_id=recruiter.id
        )

        job_web = Job(
            title="Frontend React Developer",
            description="Join our team as a Frontend Developer to build clean, responsive user interfaces. You will translate UI/UX designs from figma into working HTML, CSS, and modern Javascript. Core responsibilities include writing modular React code, styling with Tailwind CSS, and ensuring mobile responsiveness. Experience with Node.js and REST APIs is helpful.",
            required_skills="react, javascript, html, css, figma, tailwind css, node.js",
            experience_years=1,
            education="Bachelor",
            recruiter_id=recruiter.id
        )

        job_devops = Job(
            title="Cloud DevOps Engineer",
            description="We are looking for a Cloud DevOps Engineer to manage our cloud infrastructure. The ideal candidate has strong linux system administration skills, extensive hands-on experience with AWS, docker containerization, and kubernetes orchestration. You will establish automation pipelines using CI/CD tools like Jenkins/GitLab CI and maintain version control via Git.",
            required_skills="aws, docker, kubernetes, linux, git, ci/cd, jenkins",
            experience_years=3,
            education="Bachelor",
            recruiter_id=recruiter.id
        )

        db.session.add(job_ml)
        db.session.add(job_web)
        db.session.add(job_devops)
        db.session.commit()
        
        print("Successfully seeded 3 job postings!")
        print("-" * 50)
        print("Login credentials for testing:")
        print("Recruiter: recruiter@example.com / recruiter123")
        print("Candidate: candidate@example.com / candidate123")
        print("-" * 50)

if __name__ == "__main__":
    seed_database()
