"""
Model predictor module for using trained models in the application
"""

import os
import pickle
import numpy as np
from typing import Optional

class ModelPredictor:
    """Wrapper for loading and using trained models"""
    
    def __init__(self, model_path: str = 'trained_model.pkl'):
        self.model = None
        self.model_path = model_path
        self.load_model()
    
    def load_model(self):
        """Load the trained model"""
        if os.path.exists(self.model_path):
            try:
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)
                print(f"Model loaded successfully from {self.model_path}")
            except Exception as e:
                print(f"Error loading model: {e}")
                self.model = None
        else:
            print(f"Model file {self.model_path} not found. Using rule-based scoring.")
            self.model = None
    
    def predict_score(self, resume_text: str, job_description: str) -> Optional[float]:
        """Predict match score using trained model"""
        if self.model is None:
            return None
        
        try:
            score = self.model.predict(resume_text, job_description)
            return float(score)
        except Exception as e:
            print(f"Error in prediction: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if model is available"""
        return self.model is not None

