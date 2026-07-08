import docx
import os

def generate_resume():
    doc = docx.Document()
    
    # Title / Name
    p_name = doc.add_paragraph()
    r_name = p_name.add_run("Rahul Kumar")
    r_name.bold = True
    r_name.font.size = docx.shared.Pt(24)
    p_name.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.CENTER
    
    # Contact Info
    p_contact = doc.add_paragraph()
    p_contact.add_run("Email: rahul.kumar@example.com | Phone: +91 98765 43210 | Location: Bangalore, India")
    p_contact.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.CENTER
    
    # Objective
    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph(
        "Highly motivated Software Engineer with over 3 years of professional experience designing, building, and deploying "
        "data-driven software solutions. Passionate about machine learning algorithms, model training, and data visualization. "
        "Experienced in working within collaborative Agile teams and employing modern DevOps practices like containerization."
    )
    
    # Skills
    doc.add_heading("Technical Skills", level=1)
    doc.add_paragraph(
        "Programming Languages: Python, JavaScript, SQL, HTML, CSS\n"
        "Machine Learning & Libraries: Machine Learning, Scikit-learn, Pandas, NumPy, Deep Learning, TensorFlow\n"
        "Tools & Platforms: Git, GitHub, Docker, AWS, Flask, SQLite, PostgreSQL\n"
        "Methodologies: Agile, Scrum, REST APIs"
    )
    
    # Experience
    doc.add_heading("Work Experience", level=1)
    p_job1 = doc.add_paragraph()
    r_job1 = p_job1.add_run("Associate ML Engineer | TechCorp Solutions")
    r_job1.bold = True
    p_job1.add_run("\nJune 2023 – Present")
    doc.add_paragraph(
        "- Built and deployed machine learning pipelines using Python and scikit-learn.\n"
        "- Cleaned and preprocessed large-scale structured datasets using Pandas and NumPy.\n"
        "- Utilized Docker for containerizing microservices and Git for version control.\n"
        "- Collaborated with cross-functional product teams to design robust REST APIs."
    )
    
    p_job2 = doc.add_paragraph()
    r_job2 = p_job2.add_run("Software Developer Intern | DataStart Inc.")
    r_job2.bold = True
    p_job2.add_run("\nJan 2022 – May 2023")
    doc.add_paragraph(
        "- Assisted in designing database schemas and writing efficient SQL queries in SQLite and MySQL.\n"
        "- Developed web endpoints and integrated machine learning model outputs with Flask backends.\n"
        "- Participated in daily Agile standups and code reviews."
    )
    
    # Education
    doc.add_heading("Education", level=1)
    p_edu = doc.add_paragraph()
    r_edu = p_edu.add_run("Bachelor of Technology in Computer Science")
    r_edu.bold = True
    p_edu.add_run("\nABC University, India | Graduated: 2022")
    
    # Save document
    filename = "Rahul_Resume.docx"
    doc.save(filename)
    print(f"Successfully generated test resume file: '{filename}' in {os.getcwd()}")

if __name__ == "__main__":
    generate_resume()
