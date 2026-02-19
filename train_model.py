"""
Training script for Resume-Job Description Matching Model
This script trains a machine learning model to improve resume-job matching predictions
"""

import os
import json
import pickle
import warnings
warnings.filterwarnings('ignore')

try:
    import numpy as np
    import pandas as pd
    from typing import List, Dict, Tuple
    from sklearn.model_selection import train_test_split
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    import spacy
    from sentence_transformers import SentenceTransformer
except ImportError as e:
    print(f"Error importing required packages: {e}")
    print("Please install training dependencies: pip install -r requirements_training.txt")
    raise

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model...")
    os.system("python -m spacy download en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# Load sentence transformer model for semantic embeddings
print("Loading sentence transformer model...")
sentence_model = SentenceTransformer('all-MiniLM-L6-v2')

class ResumeJobMatcher:
    """Machine learning model for resume-job description matching"""
    
    def __init__(self):
        self.sentence_model = sentence_model
        self.scoring_model = None
        self.feature_names = []
        
    def extract_features(self, resume_text: str, job_description: str) -> np.ndarray:
        """Extract comprehensive features from resume and job description"""
        features = []
        
        # 1. Semantic similarity using sentence transformers
        resume_embedding = self.sentence_model.encode(resume_text, convert_to_numpy=True)
        job_embedding = self.sentence_model.encode(job_description, convert_to_numpy=True)
        
        # Cosine similarity
        cosine_sim = np.dot(resume_embedding, job_embedding) / (
            np.linalg.norm(resume_embedding) * np.linalg.norm(job_embedding)
        )
        features.append(cosine_sim)
        
        # 2. Text length features
        features.append(len(resume_text))
        features.append(len(job_description))
        features.append(len(resume_text) / max(len(job_description), 1))
        
        # 3. Keyword overlap features
        resume_words = set(resume_text.lower().split())
        job_words = set(job_description.lower().split())
        
        # Remove stopwords
        stopwords_set = set(nlp.Defaults.stop_words)
        resume_words = resume_words - stopwords_set
        job_words = job_words - stopwords_set
        
        # Common words
        common_words = resume_words.intersection(job_words)
        features.append(len(common_words))
        features.append(len(common_words) / max(len(job_words), 1))
        
        # 4. Skills matching (load skills list)
        try:
            with open('skills.json', 'r') as f:
                skills_list = json.load(f)
        except:
            skills_list = []
        
        resume_lower = resume_text.lower()
        job_lower = job_description.lower()
        
        resume_skills = [s for s in skills_list if s.lower() in resume_lower]
        job_skills = [s for s in skills_list if s.lower() in job_lower]
        matched_skills = set(resume_skills).intersection(set(job_skills))
        
        features.append(len(resume_skills))
        features.append(len(job_skills))
        features.append(len(matched_skills))
        features.append(len(matched_skills) / max(len(job_skills), 1))
        
        # 5. Experience level matching
        resume_exp = self._extract_experience_years(resume_text)
        job_exp = self._extract_experience_years(job_description)
        features.append(resume_exp)
        features.append(job_exp)
        features.append(1.0 if resume_exp >= job_exp else resume_exp / max(job_exp, 1))
        
        # 6. Section-based features
        sections = self._extract_sections(resume_text)
        for section in ['skills', 'experience', 'education', 'projects', 'certifications']:
            section_text = sections.get(section, '')
            if section_text:
                section_embedding = self.sentence_model.encode(section_text, convert_to_numpy=True)
                section_sim = np.dot(section_embedding, job_embedding) / (
                    np.linalg.norm(section_embedding) * np.linalg.norm(job_embedding)
                )
                features.append(section_sim)
            else:
                features.append(0.0)
        
        # 7. Technical term density
        resume_tech_terms = self._count_technical_terms(resume_text)
        job_tech_terms = self._count_technical_terms(job_description)
        features.append(resume_tech_terms)
        features.append(job_tech_terms)
        features.append(resume_tech_terms / max(len(resume_text.split()), 1))
        features.append(job_tech_terms / max(len(job_description.split()), 1))
        
        return np.array(features)
    
    def _extract_experience_years(self, text: str) -> float:
        """Extract years of experience from text"""
        import re
        patterns = [
            r'(\d+)\+?\s*(?:years?|yrs?).+?experience',
            r'experience.+?(\d+)\+?\s*(?:years?|yrs?)',
            r'(?:minimum|min|at least)\s+(\d+)\+?\s*(?:years?|yrs?)',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                return float(matches[0])
        return 0.0
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract sections from resume text"""
        import re
        sections = {
            'skills': '',
            'experience': '',
            'education': '',
            'projects': '',
            'certifications': ''
        }
        
        section_patterns = {
            'skills': re.compile(r'^\s*(skills?|technical\s+skills?)\b[:\-]?', re.IGNORECASE),
            'projects': re.compile(r'^\s*(projects?)\b[:\-]?', re.IGNORECASE),
            'experience': re.compile(r'^\s*(experience|work\s+history)\b[:\-]?', re.IGNORECASE),
            'education': re.compile(r'^\s*(education|academic)\b[:\-]?', re.IGNORECASE),
            'certifications': re.compile(r'^\s*(certifications?)\b[:\-]?', re.IGNORECASE)
        }
        
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            for section, pattern in section_patterns.items():
                if pattern.search(line):
                    current_section = section
                    break
            
            if current_section:
                sections[current_section] += ' ' + line
        
        return sections
    
    def _count_technical_terms(self, text: str) -> int:
        """Count technical terms in text"""
        try:
            with open('skills.json', 'r') as f:
                skills_list = json.load(f)
        except:
            skills_list = []
        
        text_lower = text.lower()
        count = sum(1 for skill in skills_list if skill.lower() in text_lower)
        return count
    
    def train(self, X: np.ndarray, y: np.ndarray):
        """Train the scoring model"""
        print("Training model...")
        
        # Use Gradient Boosting for better performance
        self.scoring_model = GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42,
            verbose=1
        )
        
        self.scoring_model.fit(X, y)
        print("Model training completed!")
    
    def predict(self, resume_text: str, job_description: str) -> float:
        """Predict match score"""
        if self.scoring_model is None:
            raise ValueError("Model not trained. Please train the model first.")
        
        features = self.extract_features(resume_text, job_description)
        score = self.scoring_model.predict([features])[0]
        return max(0, min(100, score))  # Clamp between 0 and 100


def load_training_data(data_path: str = 'training_data.json') -> Tuple[List[str], List[str], List[float]]:
    """Load training data from JSON file"""
    if not os.path.exists(data_path):
        print(f"Training data file {data_path} not found.")
        print("Creating sample training data structure...")
        create_sample_training_data(data_path)
        return [], [], []
    
    with open(data_path, 'r') as f:
        data = json.load(f)
    
    resumes = []
    job_descriptions = []
    scores = []
    
    for item in data:
        resumes.append(item['resume_text'])
        job_descriptions.append(item['job_description'])
        scores.append(item['match_score'])
    
    return resumes, job_descriptions, scores


def create_sample_training_data(data_path: str):
    """Create a sample training data structure"""
    sample_data = {
        "instructions": "Add your training data here. Each entry should have:",
        "fields": ["resume_text", "job_description", "match_score"],
        "match_score_range": "0-100",
        "data": []
    }
    
    with open(data_path, 'w') as f:
        json.dump(sample_data, f, indent=2)
    
    print(f"Sample training data structure created at {data_path}")
    print("Please add your training examples to this file.")


def generate_synthetic_training_data(num_samples: int = 50) -> List[Dict]:
    """Generate synthetic training data for initial model training"""
    synthetic_data = []
    
    # Sample resumes and job descriptions
    sample_resumes = [
        "Software Engineer with 5 years of experience in Python, JavaScript, React, and Node.js. Strong background in full-stack development and cloud technologies.",
        "Data Scientist with expertise in Machine Learning, Python, TensorFlow, and data analysis. 3 years of experience in building predictive models.",
        "Frontend Developer specializing in React, Vue.js, and modern JavaScript. 4 years of experience creating responsive web applications.",
        "Backend Developer with 6 years of experience in Java, Spring Boot, microservices, and database design. AWS certified.",
        "DevOps Engineer with 5 years of experience in Docker, Kubernetes, CI/CD pipelines, and cloud infrastructure management."
    ]
    
    sample_jobs = [
        "Looking for a Senior Software Engineer with 5+ years of experience in Python, JavaScript, React, and Node.js. Must have cloud experience.",
        "Seeking a Data Scientist with Machine Learning expertise. Python, TensorFlow, and statistical analysis required. 3+ years experience.",
        "Frontend Developer needed with React and Vue.js experience. 4+ years of frontend development required.",
        "Backend Developer position requiring Java, Spring Boot, and microservices experience. 6+ years preferred. AWS knowledge a plus.",
        "DevOps Engineer needed with Docker, Kubernetes, and CI/CD experience. 5+ years in cloud infrastructure management."
    ]
    
    # Generate matches with varying scores
    for i in range(num_samples):
        resume_idx = i % len(sample_resumes)
        job_idx = i % len(sample_jobs)
        
        # Calculate base score based on match
        base_score = 85.0 if resume_idx == job_idx else 60.0
        
        # Add some variation
        score = base_score + np.random.uniform(-10, 10)
        score = max(0, min(100, score))
        
        synthetic_data.append({
            "resume_text": sample_resumes[resume_idx],
            "job_description": sample_jobs[job_idx],
            "match_score": round(score, 1)
        })
    
    return synthetic_data


def main():
    """Main training function"""
    print("=" * 60)
    print("Resume-Job Description Matching Model Training")
    print("=" * 60)
    
    # Load or generate training data
    training_data_path = 'training_data.json'
    
    if not os.path.exists(training_data_path):
        print("\nNo training data found. Generating synthetic data for initial training...")
        synthetic_data = generate_synthetic_training_data(100)
        with open(training_data_path, 'w') as f:
            json.dump(synthetic_data, f, indent=2)
        print(f"Generated {len(synthetic_data)} synthetic training examples.")
        print("For better results, replace with real training data.")
    
    resumes, job_descriptions, scores = load_training_data(training_data_path)
    
    if len(resumes) == 0:
        print("No training data available. Exiting.")
        return
    
    print(f"\nLoaded {len(resumes)} training examples")
    
    # Initialize model
    model = ResumeJobMatcher()
    
    # Extract features
    print("\nExtracting features from training data...")
    X = []
    for resume, job_desc in zip(resumes, job_descriptions):
        features = model.extract_features(resume, job_desc)
        X.append(features)
    
    X = np.array(X)
    y = np.array(scores)
    
    print(f"Feature matrix shape: {X.shape}")
    print(f"Target vector shape: {y.shape}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    print(f"\nTraining set: {len(X_train)} examples")
    print(f"Test set: {len(X_test)} examples")
    
    # Train model
    model.train(X_train, y_train)
    
    # Evaluate
    print("\nEvaluating model...")
    y_pred_train = model.scoring_model.predict(X_train)
    y_pred_test = model.scoring_model.predict(X_test)
    
    train_mse = mean_squared_error(y_train, y_pred_train)
    test_mse = mean_squared_error(y_test, y_pred_test)
    train_mae = mean_absolute_error(y_train, y_pred_train)
    test_mae = mean_absolute_error(y_test, y_pred_test)
    train_r2 = r2_score(y_train, y_pred_train)
    test_r2 = r2_score(y_test, y_pred_test)
    
    print("\n" + "=" * 60)
    print("Training Results:")
    print("=" * 60)
    print(f"Train MSE: {train_mse:.2f}")
    print(f"Test MSE: {test_mse:.2f}")
    print(f"Train MAE: {train_mae:.2f}")
    print(f"Test MAE: {test_mae:.2f}")
    print(f"Train R²: {train_r2:.4f}")
    print(f"Test R²: {test_r2:.4f}")
    print("=" * 60)
    
    # Save model
    model_path = 'trained_model.pkl'
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"\nModel saved to {model_path}")
    print("\nTraining completed successfully!")
    print("\nTo use the trained model in your application:")
    print("1. Import the model in app.py")
    print("2. Load the model: model = pickle.load(open('trained_model.pkl', 'rb'))")
    print("3. Use model.predict(resume_text, job_description) for predictions")


if __name__ == '__main__':
    main()

