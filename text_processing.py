import re
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import spacy

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model...")
    os.system("python -m spacy download en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

def preprocess_text(text):
    text = re.sub(r'(?<!\d)\d+(?!\d)', '', text)
    text = re.sub(r'[^\w\s+#.-]', ' ', text)
    words = text.split()
    processed_words = []
    for word in words:
        if word.isupper() and len(word) >= 2:  # Likely an acronym
            processed_words.append(word)
        else:
            processed_words.append(word.lower())
    text = ' '.join(processed_words)
    
    # Lemmatize and handle stopwords
    doc = nlp(text)
    tokens = []
    for token in doc:
        if not token.is_stop and not token.is_space:
            # Keep technical terms and acronyms as is
            if token.text.isupper() or re.search(r'[+#]', token.text):
                tokens.append(token.text)
            else:
                tokens.append(token.lemma_)
    
    return " ".join(tokens)

def calculate_similarity(text1, text2):
    try:
        preprocessed_text1 = preprocess_text(text1)
        preprocessed_text2 = preprocess_text(text2)
        
        if not preprocessed_text1 or not preprocessed_text2:
            return 0.0

        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform([preprocessed_text1, preprocessed_text2])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity)
    except Exception as e:
        print(f"Error in similarity calculation: {e}")
        return 0.0