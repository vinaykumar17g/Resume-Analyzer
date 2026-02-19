from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import PyPDF2
from docx import Document
import spacy
from spacy.matcher import PhraseMatcher
import nltk
from nltk.corpus import stopwords
import re
from werkzeug.utils import secure_filename
from text_processing import preprocess_text, calculate_similarity
try:
    from model_predictor import ModelPredictor
except ImportError:
    print("Warning: Model predictor not available. Using rule-based scoring only.")
    ModelPredictor = None
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')
app = Flask(__name__)
CORS(app)
# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'docx'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create uploads directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load trained ML model if available
if ModelPredictor is not None:
    model_predictor = ModelPredictor()
else:
    model_predictor = None

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model...")
    os.system("python -m spacy download en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# Load skills dictionary from a file for better management
try:
    with open('skills.json', 'r') as f:
        SKILLS_LIST = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    SKILLS_LIST = [
        'python', 'java', 'javascript', 'html', 'css', 'react', 'vue', 'angular',
        'node.js', 'express', 'django', 'flask', 'fastapi', 'sql', 'mongodb',
        'postgresql', 'mysql', 'aws', 'azure', 'docker', 'kubernetes', 'git',
        'machine learning', 'ai', 'data science', 'statistics', 'r', 'matlab',
        'tableau', 'power bi', 'excel', 'word', 'powerpoint', 'photoshop',
        'illustrator', 'figma', 'scrum', 'agile', 'kanban', 'c++', 'c#', 'ruby',
        'php', 'swift', 'kotlin', 'typescript', 'bash', 'rest api', 'graphql',
        'tensorflow', 'pytorch', 'scikit-learn', 'numpy', 'pandas', 'linux',
        'unix', 'windows server', 'apache', 'nginx', 'jenkins', 'travis ci'
    ]
    # Optionally create the file for future use
    with open('skills.json', 'w') as f:
        json.dump(SKILLS_LIST, f, indent=4)

# Ensure some common skills exist that may be present in resumes
for extra in ['firebase', 'sqlite']:
    if extra not in [s.lower() for s in SKILLS_LIST]:
        SKILLS_LIST.append(extra)

# Create a PhraseMatcher for efficient skill matching (spaCy v3 API)
matcher = PhraseMatcher(nlp.vocab)
patterns = [nlp.make_doc(text) for text in SKILLS_LIST]
matcher.add("Skills", patterns)

def _normalize_skill_token(token: str) -> str:
    t = token.strip().lower()
    # Map common variations
    variations = {
        'nodejs': 'node.js',
        'reactjs': 'react',
        'js': 'javascript',
        'py': 'python',
        'postgres': 'postgresql',
        'mongo': 'mongodb',
        'mysql': 'sql',
    }
    return variations.get(t, t)

def _parse_skills_from_section_lines(lines):
    parsed = []
    for line in lines:
        # Drop section labels like "PROGRAMMING LANGUAGES:" "FRAMEWORKS/TOOLS:" "DATABASES:"
        cleaned = re.sub(r'^[A-Z\s/]+:\s*', '', line.strip(), flags=re.IGNORECASE)
        # Split by commas and bullets and pipes
        parts = [p.strip(' .;') for p in re.split(r',|\u2022|\u25CF|\||/|\\', cleaned) if p.strip()]
        for p in parts:
            # Keep multi-word technical tokens together (e.g., REST API)
            parsed.append(_normalize_skill_token(p))
    # Deduplicate while preserving order
    seen = set()
    unique = []
    for p in parsed:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique

def _split_projects(items):
    """Split chained projects into separate entries when multiple are merged into one line."""
    result = []
    # Primary: split by explicit project title markers like: TITLE (Tech...) Description:
    title_pattern = re.compile(r'([A-Z][A-Za-z0-9\s&\-]{2,})\s*\([^)]*\)\s*Description:', re.MULTILINE)
    # Fallback: split when a closing paren is followed later by a new TITLE (Tech...)
    fallback_splitter = re.compile(r'\)\s+(?=[A-Z][A-Za-z0-9\s\-]{2,}\s*\()')

    for item in items:
        text = item.strip()
        if not text:
            continue

        # Find title markers
        markers = list(title_pattern.finditer(text))
        if len(markers) >= 2:
            segments = []
            for i, m in enumerate(markers):
                start = m.start()
                end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
                segments.append(text[start:end].strip())
            result.extend(segments)
            continue

        # Fallback: split by ") " before next title
        chunks = fallback_splitter.split(text)
        if len(chunks) > 1:
            result.extend([c.strip() for c in chunks if c.strip()])
        else:
            result.append(text)

    # Final trim
    return [x.strip() for x in result if x and x.strip()]

def _split_certifications(items):
    result = []
    keyword_marker = re.compile(
        r'(?:\b[A-Z][A-Za-z0-9&+\-/ ]{2,}\s+(?:Certification|Certificate)\b|\bCertified\s+[A-Z][A-Za-z0-9&+\-/ ]{2,}|'
        r'(?:AWS|Azure|GCP|Google|Microsoft|Cisco|Oracle|IBM|Red Hat|CompTIA)\s+Certified[\w \-]*?)',
        re.IGNORECASE
    )
    bullet_or_sep = re.compile(r'\s*[•\u2022\u25CF]|\s*/\s*')

    for item in items:
        text = item.strip()
        if not text:
            continue
        date_re = re.compile(r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{4}\b', re.IGNORECASE)
        dates = list(date_re.finditer(text))
        if len(dates) >= 2:
            segments = []
            start_idx = 0
            for i, m in enumerate(dates):
                end_idx = m.end()
                seg = text[start_idx:end_idx].strip(' -;,.')
                if seg:
                    segments.append(seg)
                start_idx = end_idx
            # Tail after last date
            if start_idx < len(text):
                tail = text[start_idx:].strip(' -;,.')
                if tail:
                    segments.append(tail)
            # Normalize separators inside each segment (convert multiple dashes to single separators)
            cleaned = [re.sub(r'\s*[–-]\s*', ' – ', s) for s in segments]
            result.extend([c.strip() for c in cleaned if c.strip()])
            continue

        # Strategy 2: Keyword markers like 'Certified', 'Certification', providers
        markers = list(keyword_marker.finditer(text))
        if len(markers) >= 2:
            segments = []
            for i, m in enumerate(markers):
                start = m.start()
                end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
                seg = text[start:end].strip(' -;,.')
                if seg:
                    segments.append(seg)
            result.extend(segments)
            continue
        if bullet_or_sep.search(text) or text.count(',') >= 2:
            parts = [p.strip(' -;,.') for p in re.split(r'[•\u2022\u25CF]|/|,', text) if p.strip(' -;,.')]
            result.extend(parts)
        else:
            result.append(text)

    # Final trim
    return [x.strip() for x in result if x and x.strip()]

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    """Extract text from PDF file"""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() or ""
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""

def extract_text_from_docx(file_path):
    """Extract text from DOCX file"""
    try:
        doc = Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        print(f"Error reading DOCX: {e}")
        return ""

def extract_contact_info(text):
    """Extract contact information from resume text using improved regex."""
    
    # Email pattern (remains the same)
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)
    
    # IMPROVED Phone pattern that uses a non-capturing group (?:...) for the optional parts
    # to ensure re.findall captures the entire phone number string.
    phone_pattern = re.compile(
        r'(?:(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})|(?:\+?\d{10,12})'
    )
    
    phones = phone_pattern.findall(text)
    
    # Process the list of matches to get the first valid-looking number
    found_phone = "Not found"
    for match in phones:
        if match:
            found_phone = match
            break
            
    # Use spaCy NER for a more reliable name extraction
    doc = nlp(text)
    name = "Not found"
    for ent in doc.ents:
        if ent.label_ == "PERSON" and len(ent.text.split()) > 1:
            name = ent.text
            break
            
    return {
        'name': name,
        'email': emails[0] if emails else "Not found",
        'phone': found_phone
    }

def extract_skills_nlp(text):
    """Extract skills using spaCy's PhraseMatcher"""
    doc = nlp(text.lower())
    matches = matcher(doc)
    
    found_skills = []
    for match_id, start, end in matches:
        span = doc[start:end]
        found_skills.append(span.text)
        
    return sorted(list(set(found_skills)))

def analyze_job_description(job_description):
    """Analyze job description to extract skills and keywords"""
    try:
        with open('common_words.json', 'r') as f:
            common_words = set([w.strip().lower() for w in json.load(f)['common_words']])
    except Exception:
        common_words = set()
    # Also compute lemma set to catch variants (e.g., managing -> manage)
    common_words_lemmas = set()
    if common_words:
        try:
            for w in common_words:
                docw = nlp(w)
                if len(docw) == 1:
                    common_words_lemmas.add(docw[0].lemma_.lower())
                else:
                    common_words_lemmas.update([t.lemma_.lower() for t in docw])
        except Exception:
            common_words_lemmas = set()

    job_doc = nlp(job_description.lower())

    skill_phrases = []
    for chunk in job_doc.noun_chunks:
        cleaned_chunk = ' '.join([token.text for token in chunk if not token.is_stop and not token.is_punct])
        if cleaned_chunk and len(cleaned_chunk) > 2:
            skill_phrases.append(cleaned_chunk)

    technical_terms = [
        token.text for token in job_doc
        if not token.is_stop and not token.is_punct
        and len(token.text) > 2
        and not token.text.isdigit()
        and not any(char.isdigit() for char in token.text)
        and token.text.lower() not in common_words
        and token.lemma_.lower() not in common_words_lemmas
        and not token.like_num
    ]

    return skill_phrases, technical_terms, common_words

def analyze_resume_job_match(resume_text, job_description):
    """Analyze resume vs job description and return detailed scoring/results."""
    contact_info = extract_contact_info(resume_text)
    resume_skills = set(extract_skills_nlp(resume_text))
    sections = extract_sections(resume_text)

    skills_summary = sections['skills_summary']
    projects_summary = sections['projects_summary']
    experience_summary = sections['experience_summary']
    education_summary = sections['education_summary']
    certifications_summary = sections['certifications_summary']
    declaration_summary = sections['declaration_summary']

    # Load common words to filter out
    try:
        with open('common_words.json', 'r') as f:
            common_words = set([w.strip().lower() for w in json.load(f)['common_words']])
    except Exception:
        common_words = set()
    common_words_lemmas = set()
    if common_words:
        try:
            for w in common_words:
                docw = nlp(w)
                if len(docw) == 1:
                    common_words_lemmas.add(docw[0].lemma_.lower())
                else:
                    common_words_lemmas.update([t.lemma_.lower() for t in docw])
        except Exception:
            common_words_lemmas = set()

    # Build keywords from JD
    job_doc = nlp(job_description.lower())
    skill_phrases = []
    for chunk in job_doc.noun_chunks:
        cleaned_chunk = ' '.join([token.text for token in chunk if not token.is_stop and not token.is_punct])
        if cleaned_chunk and len(cleaned_chunk) > 2:
            skill_phrases.append(cleaned_chunk)

    technical_terms = [
        token.text for token in job_doc
        if not token.is_stop and not token.is_punct
        and len(token.text) > 2
        and not token.text.isdigit()
        and not any(char.isdigit() for char in token.text)
        and token.text.lower() not in common_words
        and token.lemma_.lower() not in common_words_lemmas
        and not token.like_num
    ]

    job_keywords = sorted(list(set(skill_phrases + technical_terms + list(SKILLS_LIST))))

    keyword_matches = []
    missing_keywords = []
    for keyword in job_keywords:
        key_lower = keyword.lower()
        if key_lower in common_words or key_lower in common_words_lemmas:
            continue
        if key_lower in resume_text.lower():
            keyword_matches.append(keyword)
        else:
            if (key_lower in [s.lower() for s in SKILLS_LIST] or job_description.lower().count(key_lower) > 1):
                missing_keywords.append(keyword)

    # Extract required and preferred skills
    required_skills, preferred_skills = identify_required_preferred_skills(job_description)

    # Calculate skill match scores
    required_matches = resume_skills.intersection(required_skills)
    preferred_matches = resume_skills.intersection(preferred_skills)

    required_skills_score = len(required_matches) / len(required_skills) * 100 if required_skills else 100
    preferred_skills_score = len(preferred_matches) / len(preferred_skills) * 100 if preferred_skills else 100

    # Experience level matching
    job_exp_years = extract_experience_level(job_description)
    resume_exp_years = extract_experience_level(experience_summary)

    experience_years_score = 100
    if job_exp_years > 0:
        if resume_exp_years >= job_exp_years:
            experience_years_score = 100
        else:
            experience_years_score = (resume_exp_years / job_exp_years) * 100

    # Semantic and section relevance
    semantic_similarity = calculate_similarity(resume_text, job_description) * 100

    experience_score = 0
    if experience_summary and experience_summary != "Not found":
        experience_score = calculate_similarity(experience_summary, job_description) * 100

    projects_score = 0
    if projects_summary and projects_summary != "Not found":
        projects_score = calculate_similarity(projects_summary, job_description) * 100

    education_score = 0
    if education_summary and education_summary != "Not found":
        education_score = calculate_similarity(education_summary, job_description) * 100

    cert_score = 0
    if certifications_summary and certifications_summary != "Not found":
        cert_score = calculate_similarity(certifications_summary, job_description) * 100

    # Normalize skills from section lines into canonical tokens and merge into skills_found
    if sections['skills']:
        normalized_section_skills = _parse_skills_from_section_lines(sections['skills'])
        if normalized_section_skills:
            resume_skills = resume_skills.union(set(normalized_section_skills))
            skills_summary = ", ".join(normalized_section_skills)

    # Fallbacks: If education/certifications/skills arrays are empty, try regex extraction
    if not sections['education']:
        edu_lines = re.findall(r'(?:B\.?Sc\.?|B\.Tech|M\.?Sc\.?|M\.Tech|Bachelors?|Masters?|Ph\.?D\.?|Diploma|Degree)[^\n]*', resume_text, re.IGNORECASE)
        sections['education'] = [l.strip() for l in edu_lines if l.strip()]
        if sections['education'] and not education_summary:
            education_summary = " ".join(sections['education'])
            education_score = calculate_similarity(education_summary, job_description) * 100

    if not sections['certifications']:
        cert_lines = re.findall(r'(?:Certificat(?:e|ion)|Certified|AWS\s+Certified|Azure\s+Certified|GCP\s+Certified|Cisco|Microsoft|Oracle|Coursera|Udemy|Nanodegree)[^\n]*', resume_text, re.IGNORECASE)
        sections['certifications'] = [l.strip() for l in cert_lines if l.strip()]
        if sections['certifications'] and not certifications_summary:
            certifications_summary = " ".join(sections['certifications'])
            cert_score = calculate_similarity(certifications_summary, job_description) * 100

    if not sections['skills']:
        # Simple inline skills fallback: look for lines with many commas and tech tokens
        possible_skill_lines = [ln for ln in resume_text.split('\n') if (ln.count(',') >= 2 or re.search(r'\b(java|python|sql|react|node|docker|aws|azure|linux|c\+\+|c#|kubernetes|ml|ai)\b', ln.lower()))]
        extracted = []
        for ln in possible_skill_lines:
            parts = [p.strip(' .;') for p in re.split(r',|\u2022|\u25CF|\|', ln) if p.strip()]
            extracted.extend(parts)
        if extracted:
            normalized_section_skills = _parse_skills_from_section_lines(extracted)
            sections['skills'] = normalized_section_skills
            resume_skills = resume_skills.union(set(normalized_section_skills))
            skills_summary = ", ".join(normalized_section_skills)

    # Post-process projects to split merged entries
    if sections['projects']:
        sections['projects'] = _split_projects(sections['projects'])
    # Post-process certifications to split merged entries
    if sections['certifications']:
        sections['certifications'] = _split_certifications(sections['certifications'])

    # Simple keyword match score
    dedup_job_keywords = sorted(list(set([
        token.text for token in nlp(job_description.lower())
        if not token.is_stop and not token.is_punct and len(token.text) > 2
        and token.text.lower() not in common_words
        and token.lemma_.lower() not in common_words_lemmas
    ])))
    keyword_matches_simple = [kw for kw in dedup_job_keywords if kw.lower() in resume_text.lower()]
    keyword_match_score = len(keyword_matches_simple) / len(dedup_job_keywords) * 100 if dedup_job_keywords else 0

    # Try to use ML model prediction if available, otherwise use weighted score
    ml_score = None
    if model_predictor is not None:
        ml_score = model_predictor.predict_score(resume_text, job_description)
    
    if ml_score is not None:
        # Use ML model prediction as primary score
        overall_score = ml_score
        # Blend with rule-based score for robustness (70% ML, 30% rule-based)
        weights = {
            'required_skills': 0.3,
            'preferred_skills': 0.1,
            'experience_years': 0.15,
            'experience_relevance': 0.15,
            'semantic_similarity': 0.15,
            'projects': 0.05,
            'education': 0.05,
            'certifications': 0.05
        }
        rule_based_score = (
            required_skills_score * weights['required_skills'] +
            preferred_skills_score * weights['preferred_skills'] +
            experience_years_score * weights['experience_years'] +
            experience_score * weights['experience_relevance'] +
            semantic_similarity * weights['semantic_similarity'] +
            projects_score * weights['projects'] +
            education_score * weights['education'] +
            cert_score * weights['certifications']
        )
        # Blend scores: 70% ML model, 30% rule-based
        overall_score = 0.7 * ml_score + 0.3 * rule_based_score
    else:
        # Fallback to rule-based scoring if ML model not available
        weights = {
            'required_skills': 0.3,
            'preferred_skills': 0.1,
            'experience_years': 0.15,
            'experience_relevance': 0.15,
            'semantic_similarity': 0.15,
            'projects': 0.05,
            'education': 0.05,
            'certifications': 0.05
        }
        overall_score = (
            required_skills_score * weights['required_skills'] +
            preferred_skills_score * weights['preferred_skills'] +
            experience_years_score * weights['experience_years'] +
            experience_score * weights['experience_relevance'] +
            semantic_similarity * weights['semantic_similarity'] +
            projects_score * weights['projects'] +
            education_score * weights['education'] +
            cert_score * weights['certifications']
        )

    return {
        'overall_score': round(overall_score, 1),
        'required_skills_score': round(required_skills_score, 1),
        'preferred_skills_score': round(preferred_skills_score, 1),
        'experience_years_score': round(experience_years_score, 1),
        'experience_relevance_score': round(experience_score, 1),
        'experience_score': round(experience_score, 1),
        'semantic_similarity': round(semantic_similarity, 1),
        'projects_score': round(projects_score, 1),
        'education_score': round(education_score, 1),
        'cert_score': round(cert_score, 1),
        'keyword_match_score': round(keyword_match_score, 1),
        'required_skills_found': sorted(list(required_matches)),
        'preferred_skills_found': sorted(list(preferred_matches)),
        'missing_required_skills': sorted(list(required_skills - required_matches)),
        'missing_preferred_skills': sorted(list(preferred_skills - preferred_matches)),
        'keyword_matches': sorted(keyword_matches),
        'missing_keywords': sorted(missing_keywords[:10]),
        'years_of_experience': resume_exp_years,
        'required_experience': job_exp_years,
        'contact_info': contact_info,
        'skills_found': sorted(list(resume_skills)),
        'skills_extracted': sections['skills'],
        'projects': sections['projects'],
        'experience': sections['experience'],
        'education': sections['education'],
        'certifications': sections['certifications'],
        'declaration': declaration_summary
    }

def extract_sections(text):
    """Extract sections like Skills, Projects, Experience, Education, and Certifications using robust patterns."""
    # Common headers (support variations and punctuation)
    section_patterns = {
        'skills': re.compile(r'^\s*(skills?|technical\s+skills?|core\s+competenc(?:y|ies))\b[:\-]?', re.IGNORECASE),
        'projects': re.compile(r'^\s*(projects?|personal\s+projects?|academic\s+projects?)\b[:\-]?', re.IGNORECASE),
        'experience': re.compile(r'^\s*(experience|work\s+history|professional\s+experience|employment\s+history)\b[:\-]?', re.IGNORECASE),
        'education': re.compile(r'^\s*(education|academic\s+background|degrees|qualifications|academics)\b[:\-]?', re.IGNORECASE),
        'certifications': re.compile(r'^\s*(certifications?|licensures?|certificates?)\b[:\-]?', re.IGNORECASE),
        'declaration': re.compile(r'^\s*(declaration)\b[:\-]?', re.IGNORECASE)
    }

    sections = {
        'skills': [],
        'projects': [],
        'experience': [],
        'education': [],
        'certifications': [],
        'declaration': ""
    }

    lines = [l.rstrip() for l in text.split('\n')]
    current_section = None

    # Item/bullet detectors
    bullet_pattern = re.compile(r'^\s*(?:[-*•●\u2022\u25CF]|\d+[.)])\s+')
    # If skills appear inline comma-separated after header
    comma_split_sections = {'skills'}

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        # Detect headers
        header_matched = False
        for key, pattern in section_patterns.items():
            if pattern.search(line):
                current_section = key
                header_matched = True
                # If the header contains inline content after a colon, capture it
                inline = re.split(r':|-', line, maxsplit=1)
                if len(inline) == 2 and current_section in comma_split_sections:
                    inline_content = inline[1].strip()
                    if inline_content:
                        # Split by commas for skills
                        parts = [p.strip() for p in re.split(r',|\u2022|\u25CF', inline_content) if p.strip()]
                        sections[current_section].extend(parts)
                break

        if header_matched:
            continue

        if current_section:
            if current_section in ['skills']:
                # Accept bullets or comma-separated lines
                if bullet_pattern.match(line):
                    clean = bullet_pattern.sub('', line)
                    parts = [p.strip() for p in re.split(r',|\u2022|\u25CF', clean) if p.strip()]
                    sections[current_section].extend(parts)
                else:
                    parts = [p.strip() for p in re.split(r',|\u2022|\u25CF', line) if p.strip()]
                    if parts:
                        sections[current_section].extend(parts)
            elif current_section in ['projects', 'experience', 'education', 'certifications']:
                if bullet_pattern.match(line):
                    clean = bullet_pattern.sub('', line)
                    sections[current_section].append(clean)
                else:
                    if sections[current_section]:
                        sections[current_section][-1] += ' ' + line
                    else:
                        sections[current_section].append(line)
            elif current_section == 'declaration':
                sections[current_section] += (' ' if sections[current_section] else '') + line

    return {
        'skills': [s for s in [x.strip(' .;') for x in sections['skills']] if s],
        'projects': sections['projects'],
        'experience': sections['experience'],
        'education': sections['education'],
        'certifications': sections['certifications'],
        'skills_summary': ", ".join([s for s in [x.strip(' .;') for x in sections['skills']] if s]),
        'projects_summary': " ".join(sections['projects']),
        'experience_summary': " ".join(sections['experience']),
        'education_summary': " ".join(sections['education']),
        'certifications_summary': " ".join(sections['certifications']),
        'declaration_summary': sections['declaration']
    }


# Use preprocess_text and calculate_similarity from text_processing module

def extract_experience_level(text):
    """Extract years of experience from text."""
    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?).+?experience',
        r'experience.+?(\d+)\+?\s*(?:years?|yrs?)',
        r'(?:minimum|min|at least)\s+(\d+)\+?\s*(?:years?|yrs?)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text.lower())
        if matches:
            return int(matches[0])
    return 0

def identify_required_preferred_skills(job_description):
    """Separate required and preferred skills from job description."""
    required = set()
    preferred = set()
    
    # Common patterns for required and preferred skills
    required_patterns = [
        r'required:(.+?)(?=preferred:|$)',
        r'requirements?:(.+?)(?=preferred:|$)',
        r'must have:(.+?)(?=preferred:|$)',
        r'essential:(.+?)(?=preferred:|$)'
    ]
    
    preferred_patterns = [
        r'preferred:(.+?)(?=required:|$)',
        r'nice to have:(.+?)(?=required:|$)',
        r'desirable:(.+?)(?=required:|$)',
        r'plus:(.+?)(?=required:|$)'
    ]
    
    # Extract skills using patterns
    for pattern in required_patterns:
        matches = re.findall(pattern, job_description, re.IGNORECASE | re.DOTALL)
        for match in matches:
            skills = extract_skills_nlp(match)
            required.update(skills)
    
    for pattern in preferred_patterns:
        matches = re.findall(pattern, job_description, re.IGNORECASE | re.DOTALL)
        for match in matches:
            skills = extract_skills_nlp(match)
            preferred.update(skills)
    
    # If no explicit required/preferred sections found, consider all skills as required
    if not (required or preferred):
        all_skills = set(extract_skills_nlp(job_description))
        required = all_skills
    
    return required, preferred

@app.route('/api/analyze', methods=['POST'])
def analyze_resume():
    """Main endpoint for resume analysis"""
    try:
        if 'resume' not in request.files:
            return jsonify({'error': 'No resume file provided'}), 400
        
        resume_file = request.files['resume']
        job_description = request.form.get('job_description', '')
        
        if resume_file.filename == '':
            return jsonify({'error': 'No resume file selected'}), 400
        
        if not job_description.strip():
            return jsonify({'error': 'Job description is required'}), 400
        
        if not allowed_file(resume_file.filename):
            return jsonify({'error': 'Invalid file type. Only PDF and DOCX files are allowed'}), 400
        
        # Save file temporarily
        filename = secure_filename(resume_file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        resume_file.save(file_path)
        
        try:
            # Extract text based on file type
            if filename.endswith('.pdf'):
                resume_text = extract_text_from_pdf(file_path)
            elif filename.endswith('.docx'):
                resume_text = extract_text_from_docx(file_path)
            else:
                return jsonify({'error': 'Unsupported file type'}), 400
            
            if not resume_text.strip():
                return jsonify({'error': 'Could not extract text from the resume file'}), 400
            
            # Analyze the resume
            analysis_result = analyze_resume_job_match(resume_text, job_description)
            
            # Clean up the uploaded file
            os.remove(file_path)
            
            return jsonify(analysis_result)
            
        except Exception as e:
            # Clean up the uploaded file in case of error
            if os.path.exists(file_path):
                os.remove(file_path)
            print(f"Analysis failed: {str(e)}")
            return jsonify({'error': f'Analysis failed: {str(e)}'}), 500
            
    except Exception as e:
        print(f"Request processing failed: {str(e)}")
        return jsonify({'error': f'Request processing failed: {str(e)}'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'AI Resume Analyzer is running'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)