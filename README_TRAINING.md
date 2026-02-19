# Resume Analyzer - Model Training Guide

This guide explains how to train the machine learning model to improve resume-job description matching predictions.

## Overview

The training system uses:
- **Sentence Transformers** for semantic understanding
- **Gradient Boosting Regressor** for score prediction
- **Comprehensive feature extraction** from resumes and job descriptions

## Setup

### 1. Install Training Dependencies

```bash
pip install -r requirements_training.txt
```

### 2. Download Required Models

The training script will automatically download:
- spaCy English model (`en_core_web_sm`)
- Sentence Transformer model (`all-MiniLM-L6-v2`)

## Training the Model

### Quick Start (Synthetic Data)

For initial testing, the script can generate synthetic training data:

```bash
python train_model.py
```

This will:
1. Generate 100 synthetic training examples
2. Train the model
3. Save the model to `trained_model.pkl`
4. Display training metrics

### Using Your Own Training Data

1. **Create Training Data File**

Create a file named `training_data.json` with the following structure:

```json
[
  {
    "resume_text": "Full resume text here...",
    "job_description": "Full job description here...",
    "match_score": 85.5
  },
  {
    "resume_text": "Another resume...",
    "job_description": "Another job description...",
    "match_score": 72.3
  }
]
```

2. **Match Score Guidelines**

- **90-100**: Excellent match, highly qualified
- **70-89**: Good match, well qualified
- **50-69**: Fair match, some gaps
- **30-49**: Poor match, significant gaps
- **0-29**: Very poor match, not qualified

3. **Run Training**

```bash
python train_model.py
```

The script will:
- Load your training data
- Extract features from each resume-job pair
- Train the model
- Evaluate on test set
- Save the trained model

## Model Features

The model extracts the following features:

1. **Semantic Similarity**: Using sentence transformers
2. **Text Length**: Resume and job description lengths
3. **Keyword Overlap**: Common words and phrases
4. **Skills Matching**: Technical skills found in both
5. **Experience Level**: Years of experience matching
6. **Section Relevance**: Skills, experience, education, projects, certifications
7. **Technical Term Density**: Frequency of technical terms

## Model Evaluation

After training, you'll see metrics:

- **MSE (Mean Squared Error)**: Lower is better
- **MAE (Mean Absolute Error)**: Lower is better
- **R² Score**: Higher is better (closer to 1.0)

## Using the Trained Model

Once trained, the model is automatically used in the main application:

1. The model is loaded when `app.py` starts
2. If available, predictions use 70% ML model + 30% rule-based scoring
3. If model not available, falls back to rule-based scoring

## Improving Model Performance

### 1. Add More Training Data

More diverse training examples improve accuracy:
- Different industries
- Various experience levels
- Different resume formats
- Various job types

### 2. Fine-tune Hyperparameters

Edit `train_model.py` to adjust:
- `n_estimators`: Number of trees (default: 100)
- `learning_rate`: Learning rate (default: 0.1)
- `max_depth`: Tree depth (default: 5)

### 3. Feature Engineering

Add custom features in `extract_features()` method:
- Industry-specific keywords
- Education level matching
- Certification relevance
- Location matching

## Retraining

To retrain with new data:

1. Update `training_data.json` with new examples
2. Run `python train_model.py`
3. The new model will replace `trained_model.pkl`
4. Restart the Flask application

## Troubleshooting

### Model Not Loading

- Check that `trained_model.pkl` exists
- Verify file permissions
- Check for version compatibility issues

### Poor Predictions

- Add more training examples
- Ensure training data quality
- Check feature extraction
- Review training metrics

### Memory Issues

- Reduce training data size
- Use smaller sentence transformer model
- Reduce `n_estimators` in model

## Example Training Data

```json
[
  {
    "resume_text": "Software Engineer with 5 years of experience in Python, JavaScript, React, and Node.js. Strong background in full-stack development and cloud technologies like AWS.",
    "job_description": "Looking for a Senior Software Engineer with 5+ years of experience in Python, JavaScript, React, and Node.js. Must have cloud experience with AWS.",
    "match_score": 92.5
  },
  {
    "resume_text": "Data Scientist with expertise in Machine Learning, Python, TensorFlow, and data analysis. 3 years of experience in building predictive models.",
    "job_description": "Seeking a Data Scientist with Machine Learning expertise. Python, TensorFlow, and statistical analysis required. 3+ years experience.",
    "match_score": 88.0
  }
]
```

## Next Steps

1. Collect real resume-job description pairs
2. Manually score them based on actual hiring decisions
3. Train the model with this data
4. Evaluate on held-out test set
5. Deploy and monitor performance

