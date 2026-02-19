import re
import spacy
from spacy.matcher import PhraseMatcher
import json
from typing import List, Set, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class SkillExtractor:
    def __init__(self):
        self.nlp = spacy.load("en_core_web_sm")
        try:
            with open('skills.json', 'r') as f:
                self.skills_list = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.skills_list = []
        self.matcher = PhraseMatcher(self.nlp.vocab)
        patterns = [self.nlp.make_doc(text.lower()) for text in self.skills_list]
        self.matcher.add("Skills", None, *patterns)
        self.vectorizer = TfidfVectorizer()

    def extract_skills(self, text: str) -> Set[str]:
        """Extract skills from text using spaCy matcher and NLP techniques."""
        doc = self.nlp(text.lower())
        
        # Get skills from matcher
        matched_skills = set()
        matches = self.matcher(doc)
        for match_id, start, end in matches:
            skill = doc[start:end].text
            matched_skills.add(skill)
        for chunk in doc.noun_chunks:
            chunk_text = ' '.join(token.text for token in chunk 
                                if not token.is_stop and not token.is_punct)
            if chunk_text and len(chunk_text) > 2:
                matched_skills.add(chunk_text)

        return {skill for skill in matched_skills 
                if not self._is_invalid_skill(skill)}

    def _is_invalid_skill(self, text: str) -> bool:
        if not text or len(text) < 3:
            return True

        if re.match(r'^[\d,.]+$|^\d+[–-]\d+$', text):
            return True
        if re.match(r'^\$?\d{1,3}(?:,\d{3})*(?:\.\d{2})?$', text):
            return True
        if re.match(r'^\d{4}$|^\d{1,2}/\d{1,2}/\d{2,4}$', text):
            return True
        common_words = {
            'salary', 'experience', 'year', 'years', 'month', 'months',
            'week', 'weeks', 'day', 'days', 'hour', 'hours', 'time',
            'full', 'part', 'required', 'optional', 'preferred',
            'qualification', 'qualifications', 'requirement', 'requirements',
            'responsibility', 'responsibilities', 'duty', 'duties',
            'skill', 'skills', 'ability', 'abilities', 'opportunity',
            'opportunities', 'position', 'positions', 'job', 'jobs',
            'work', 'working', 'based', 'location', 'locations',
            'remote', 'office', 'company', 'benefits', 'insurance'
        }
        if text.lower() in common_words:
            return True

        return False

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between two texts."""
        try:
            # Convert texts to TF-IDF vectors
            tfidf_matrix = self.vectorizer.fit_transform([text1, text2])
            
            # Calculate cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            return float(similarity)
        except Exception as e:
            print(f"Error in similarity calculation: {str(e)}")
            return 0.0

    def analyze_job_skills(self, job_text: str, resume_text: str) -> Tuple[List[str], List[str]]:
        """Analyze skills present in job description and missing from resume."""
        # Extract skills from both texts
        job_skills = self.extract_skills(job_text)
        resume_skills = self.extract_skills(resume_text)

        # Find matching and missing skills
        matched_skills = []
        missing_skills = []

        for skill in job_skills:
            # Check if the skill or a similar variant exists in resume
            if any(self._are_similar_skills(skill, res_skill) 
                  for res_skill in resume_skills):
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)

        return matched_skills, missing_skills

    def _are_similar_skills(self, skill1: str, skill2: str) -> bool:
        """Check if two skills are similar or variations of each other."""
        skill1 = skill1.lower()
        skill2 = skill2.lower()

        # Direct match
        if skill1 == skill2:
            return True

        # One contains the other
        if skill1 in skill2 or skill2 in skill1:
            return True
        variations = {
            'js': 'javascript',
            'py': 'python',
            'react': 'reactjs',
            'node': 'nodejs',
            'ts': 'typescript',
            'ui': 'user interface',
            'ux': 'user experience',
            'aws': 'amazon web services',
            'ml': 'machine learning',
            'ai': 'artificial intelligence',
            'db': 'database',
            'admin': 'administrator',
        }

        # Check variations
        skill1_var = variations.get(skill1, skill1)
        skill2_var = variations.get(skill2, skill2)
        if skill1_var == skill2_var:
            return True

        # Calculate semantic similarity for longer phrases
        if len(skill1.split()) > 1 or len(skill2.split()) > 1:
            similarity = self.calculate_similarity(skill1, skill2)
            if similarity > 0.8:  # High similarity threshold
                return True

        return False