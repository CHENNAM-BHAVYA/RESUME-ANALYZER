import os
import re
import json
import datetime
from pypdf import PdfReader
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Predefined skill vocabulary classified into Hard and Soft Skills
HARD_SKILLS = [
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'c', 'ruby', 'php', 'swift', 'kotlin', 'go', 'rust', 'scala', 'r', 'matlab', 'perl', 'shell scripting', 'bash',
    'react', 'angular', 'vue', 'node.js', 'express', 'django', 'flask', 'fastapi', 'spring boot', 'laravel', 'asp.net', 'jquery', 'bootstrap', 'tailwind css', 'next.js', 'nuxt.js',
    'sql', 'mysql', 'postgresql', 'sqlite', 'mongodb', 'redis', 'cassandra', 'oracle', 'mssql', 'mariadb', 'dynamodb', 'firebase',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git', 'github', 'gitlab', 'ansible', 'terraform', 'ci/cd', 'linux', 'nginx', 'apache',
    'machine learning', 'deep learning', 'artificial intelligence', 'nlp', 'computer vision', 'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy', 'scipy', 'nltk', 'spacy', 'opencv', 'tableau', 'powerbi', 'data analytics', 'data science',
    'rest api', 'graphql', 'grpc', 'microservices', 'system design', 'cybersecurity', 'cryptography', 'blockchain', 'qa testing', 'selenium', 'cypress', 'unit testing'
]

SOFT_SKILLS = [
    'agile', 'scrum', 'project management', 'jira', 'confluence', 'ui/ux design', 'figma', 'photoshop', 'illustrator',
    'communication', 'leadership', 'teamwork', 'collaboration', 'problem solving', 'critical thinking', 'time management'
]

SKILLS_DICTIONARY = HARD_SKILLS + SOFT_SKILLS

# Synonym mappings for skills to resolve abbreviations/aliases
SYNONYM_MAP = {
    'ml': 'machine learning',
    'dl': 'deep learning',
    'nlp': 'nlp',
    'natural language processing': 'nlp',
    'ai': 'artificial intelligence',
    'react.js': 'react',
    'reactjs': 'react',
    'nodejs': 'node.js',
    'node': 'node.js',
    'js': 'javascript',
    'ts': 'typescript',
    'k8s': 'kubernetes',
    'postgres': 'postgresql',
    'github': 'git',
    'cicd': 'ci/cd',
    'devops': 'ci/cd'
}

# Month translation helper for duration calculations
MONTHS = {
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
    'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
    'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
    'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
}

# Action verbs to analyze resume impact
ACTION_VERBS = [
    'led', 'developed', 'managed', 'designed', 'implemented', 'created', 'optimized',
    'improved', 'analyzed', 'established', 'built', 'engineered', 'spearheaded',
    'coordinated', 'executed', 'delivered', 'achieved', 'launched', 'formulated', 'trained'
]

def extract_text_from_pdf(file_path):
    text = ""
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
    return text

def extract_text_from_docx(file_path):
    text = ""
    try:
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            if para.text:
                text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
    return text

def extract_text(file_path):
    _, ext = os.path.splitext(file_path.lower())
    if ext == '.pdf':
        return extract_text_from_pdf(file_path)
    elif ext == '.docx':
        return extract_text_from_docx(file_path)
    return ""

def parse_contact_info(text):
    # Email regex
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    email_match = re.search(email_pattern, text)
    email = email_match.group(0) if email_match else None
    
    # Phone regex
    phone_pattern = r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else None
    
    # Name extraction heuristic: First few non-empty lines that don't contain contact details
    name = None
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    for line in lines[:5]:
        if email and email in line:
            continue
        if phone and any(char in line for char in phone if char.isdigit()):
            continue
        if '@' in line or 'http' in line or 'www.' in line or '.com' in line:
            continue
        if line.lower() in ['resume', 'cv', 'curriculum vitae', 'summary', 'profile', 'contact']:
            continue
        clean_line = re.sub(r'[^a-zA-Z\s]', '', line).strip()
        if len(clean_line) > 2 and len(clean_line.split()) <= 4:
            name = clean_line
            break
            
    if not name:
        name = "Unknown Candidate"
        
    return name, email, phone

def parse_skills(text):
    extracted_skills = set()
    text_lower = text.lower()
    
    # 1. Match from vocabulary dictionary
    for skill in SKILLS_DICTIONARY:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if '+' in skill or '.' in skill:
            pattern = r'(?:^|[\s,;:\(\)])' + re.escape(skill) + r'(?:$|[\s,;:\(\)])'
        if re.search(pattern, text_lower):
            extracted_skills.add(skill)
            
    # 2. Check synonyms directly and map to standard form
    for syn_key, canonical in SYNONYM_MAP.items():
        pattern = r'\b' + re.escape(syn_key) + r'\b'
        if '+' in syn_key or '.' in syn_key:
            pattern = r'(?:^|[\s,;:\(\)])' + re.escape(syn_key) + r'(?:$|[\s,;:\(\)])'
        if re.search(pattern, text_lower):
            extracted_skills.add(canonical)
            
    return list(extracted_skills)

def parse_experience_from_dates(text):
    text_lower = text.lower()
    # Matches patterns like "June 2023 - Present" or "Jan 2022 - May 2023"
    # Using capturing group for the end month (group 4) and end year (group 5)
    pattern = r'\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{4})\s*[\-–—]\s*(present|((?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{4})))'
    
    matches = re.findall(pattern, text_lower)
    total_months = 0
    
    for match in matches:
        try:
            start_month_str = match[0]
            start_year = int(match[1])
            end_val = match[2]
            
            start_month = MONTHS.get(start_month_str, 1)
            
            if 'present' in end_val:
                now = datetime.datetime.now()
                end_month = now.month
                end_year = now.year
            else:
                # Group 3 is end_month (match[3]), Group 4 is end_year (match[4])
                end_month_str = match[3]
                end_month = MONTHS.get(end_month_str.strip(), 1)
                end_year = int(match[4])
                
            months = (end_year - start_year) * 12 + (end_month - start_month)
            if months > 0:
                total_months += months
        except Exception as e:
            print(f"Error parsing date match {match}: {e}")
            continue
            
    if total_months > 0:
        return round(total_months / 12.0, 1)
    return 0.0

def parse_experience_years(text):
    exp_from_dates = parse_experience_from_dates(text)
    
    patterns = [
        r'(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+professional|\s+work)?\s+(?:experience|exp)\b',
        r'(?:experience|exp)(?:\s+of)?\s+(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\b',
        r'(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\s+(?:work|professional)\s+experience\b',
        r'(\d+(?:\.\d+)?)\+\s*years?\b'
    ]
    
    experience_values = [exp_from_dates]
    text_lower = text.lower()
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        for val in matches:
            try:
                experience_values.append(float(val))
            except ValueError:
                continue
                
    if experience_values:
        valid_exp = [e for e in experience_values if e <= 40]
        if valid_exp:
            return max(valid_exp)
            
    return 0.0

def parse_education(text):
    text_lower = text.lower()
    degrees = {
        'phd': ['ph.d', 'phd', 'doctor of philosophy'],
        'master': ['master', 'm.tech', 'mtech', 'm.s.', 'ms', 'mca', 'mba', 'm.sc', 'msc'],
        'bachelor': ['bachelor', 'b.tech', 'btech', 'b.s.', 'bs', 'b.e.', 'be', 'bca', 'bba', 'b.sc', 'bsc'],
        'diploma': ['diploma'],
        'highschool': ['high school', 'secondary school', 'hsc', 'intermediate']
    }
    
    extracted_degrees = []
    for deg_type, keywords in degrees.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                extracted_degrees.append(deg_type)
                break
                
    if 'phd' in extracted_degrees:
        return 'PhD'
    elif 'master' in extracted_degrees:
        return 'Master'
    elif 'bachelor' in extracted_degrees:
        return 'Bachelor'
    elif 'diploma' in extracted_degrees:
        return 'Diploma'
    elif 'highschool' in extracted_degrees:
        return 'High School'
    return 'None'

def clean_text_for_tfidf(text):
    # Remove email, phone, and URLs
    text = re.sub(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', ' ', text)
    text = re.sub(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b', ' ', text)
    text = re.sub(r'https?://\S+|www\.\S+', ' ', text)
    # Retain only letters, numbers, and basic symbols, lowercase it
    text = re.sub(r'[^a-zA-Z0-9\s\.\+\#\-]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.lower().strip()

def calculate_tfidf_similarity(resume_text, job_desc):
    clean_resume = clean_text_for_tfidf(resume_text)
    clean_job = clean_text_for_tfidf(job_desc)
    
    if not clean_resume or not clean_job:
        return 0.0
    try:
        # Use n-grams (1,2) to capture double word phrases
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english')
        tfidf = vectorizer.fit_transform([clean_resume, clean_job])
        sim = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
        return float(sim * 100)
    except Exception as e:
        print(f"Error calculating TF-IDF: {e}")
        return 0.0

def evaluate_resume(resume_text, job):
    # Standardize input
    text_lower = resume_text.lower()
    
    # 1. Extractor Parsed Details
    res_skills = parse_skills(resume_text)
    res_exp = parse_experience_years(resume_text)
    res_edu = parse_education(resume_text)
    parsed_name, parsed_email, parsed_phone = parse_contact_info(resume_text)
    
    # 2. Job details
    job_skills = job.get_skills_list()
    job_exp = job.experience_years
    job_edu = job.education
    
    # --- SECTION A: CLASSIFIED SKILL MATCHING (40% weight) ---
    # Divide job skills into hard vs soft skills
    job_hard = [s for s in job_skills if s in HARD_SKILLS]
    job_soft = [s for s in job_skills if s in SOFT_SKILLS]
    
    # If a skill isn't in either, default to Hard Skill
    for s in job_skills:
        if s not in job_hard and s not in job_soft:
            job_hard.append(s)
            
    matched_hard = [s for s in job_hard if s in res_skills]
    missing_hard = [s for s in job_hard if s not in res_skills]
    
    matched_soft = [s for s in job_soft if s in res_skills]
    missing_soft = [s for s in job_soft if s not in res_skills]
    
    hard_score = (len(matched_hard) / len(job_hard) * 100.0) if job_hard else 100.0
    soft_score = (len(matched_soft) / len(job_soft) * 100.0) if job_soft else 100.0
    
    # Weighted Skill Score: 70% Hard Skills, 30% Soft Skills
    skill_score = (0.7 * hard_score) + (0.3 * soft_score)
    
    # --- SECTION B: ATS FORMATTING AUDIT (20% weight) ---
    # Check for core details
    email_found = bool(parsed_email)
    phone_found = bool(parsed_phone)
    linkedin_found = bool(re.search(r'linkedin\.com/in/[a-zA-Z0-9_-]+', text_lower))
    
    # Audit section headings
    sections_found = []
    sections_missing = []
    
    sections_dict = {
        'Work Experience': r'\b(experience|history|employment|work|career)\b',
        'Education': r'\b(education|academic|qualifications|degree)\b',
        'Skills': r'\b(skills|competencies|expertise|abilities)\b',
        'Projects': r'\b(projects|portfolio|research)\b'
    }
    
    for sec_name, sec_regex in sections_dict.items():
        if re.search(sec_regex, text_lower):
            sections_found.append(sec_name)
        else:
            sections_missing.append(sec_name)
            
    heading_score = (len(sections_found) / len(sections_dict)) * 100.0
    
    # ATS formatting score distribution:
    # 25% Email, 25% Phone, 25% LinkedIn, 25% Sections found
    ats_score = (int(email_found) * 25) + (int(phone_found) * 25) + (int(linkedin_found) * 25) + (heading_score * 0.25)
    
    # --- SECTION C: EXPERIENCE & TARGET TITLE MATCHING (20% weight) ---
    # Exp years alignment
    if job_exp > 0:
        exp_score = min((res_exp / job_exp) * 100.0, 100.0)
    else:
        exp_score = 100.0
        
    # Job Title Match
    # Check if target title words (e.g. "developer", "engineer", "machine learning") appear in candidate text
    job_title_words = [w.strip() for w in re.split(r'[\s,\-/]', job.title.lower()) if len(w.strip()) > 2]
    matched_title_words = [w for w in job_title_words if w in text_lower]
    title_match_score = (len(matched_title_words) / len(job_title_words) * 100.0) if job_title_words else 100.0
    
    experience_score = (0.7 * exp_score) + (0.3 * title_match_score)
    
    # --- SECTION D: SEMANTIC & READABILITY FIT (20% weight) ---
    tfidf_score = calculate_tfidf_similarity(resume_text, job.description)
    
    # Word count evaluation (Ideal: 400 - 1000 words)
    word_count = len(resume_text.split())
    if 400 <= word_count <= 1000:
        word_count_score = 100.0
    else:
        # Subtract penalty for too long or too short resumes
        word_count_score = max(0.0, 100.0 - abs(word_count - 700) * 0.1)
        
    # Action verbs check (Ideal: at least 10 verbs used)
    verbs_found = [v for v in ACTION_VERBS if re.search(r'\b' + re.escape(v) + r'\b', text_lower)]
    action_score = min((len(verbs_found) / 10.0) * 100.0, 100.0)
    
    semantic_score = (0.6 * tfidf_score) + (0.2 * word_count_score) + (0.2 * action_score)
    
    # --- FINAL OVERALL score ---
    # 40% Skills, 20% ATS Format, 20% Experience, 20% Semantic/Readability
    overall_score = (0.4 * skill_score) + (0.2 * ats_score) + (0.2 * experience_score) + (0.2 * semantic_score)
    overall_score = round(overall_score, 2)
    
    match_details = {
        # Skills
        'matched_hard_skills': [s.upper() for s in matched_hard],
        'missing_hard_skills': [s.upper() for s in missing_hard],
        'matched_soft_skills': [s.upper() for s in matched_soft],
        'missing_soft_skills': [s.upper() for s in missing_soft],
        'all_candidate_skills': [s.upper() for s in res_skills],
        
        # ATS audit
        'email_found': email_found,
        'phone_found': phone_found,
        'linkedin_found': linkedin_found,
        'sections_found': sections_found,
        'sections_missing': sections_missing,
        
        # Experience
        'extracted_experience': res_exp,
        'required_experience': job_exp,
        'extracted_education': res_edu,
        'required_education': job_edu,
        'job_title_matched': title_match_score >= 50.0,
        
        # Readability
        'word_count': word_count,
        'action_verbs_found': [v.upper() for v in verbs_found],
        
        # Scores
        'ats_score': round(ats_score, 2),
        'semantic_score': round(semantic_score, 2)
    }
    
    return {
        'overall_score': overall_score,
        'skill_score': round(skill_score, 2),
        'ats_score': round(ats_score, 2),
        'experience_score': round(experience_score, 2),
        'tfidf_score': round(tfidf_score, 2), # Keep tfidf score backward-compatible
        'semantic_score': round(semantic_score, 2),
        'match_details': match_details
    }
