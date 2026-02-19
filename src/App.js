import React, { useState } from 'react';
import axios from 'axios';
import { useDropzone } from 'react-dropzone';

const API_BASE_URL = 'http://localhost:5000/api';

const App = () => {
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescription, setJobDescription] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState('');

  const onDrop = (acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      setResumeFile(acceptedFiles[0]);
      setError('');
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx']
    },
    multiple: false
  });

  const handleAnalyze = async () => {
    if (!resumeFile) {
      setError('Please upload a resume file');
      return;
    }

    if (!jobDescription.trim()) {
      setError('Please enter a job description');
      return;
    }

    setIsAnalyzing(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('resume', resumeFile);
      formData.append('job_description', jobDescription);

      const response = await axios.post(`${API_BASE_URL}/analyze`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setAnalysisResult(response.data);
    } catch (err) {
      setError(err.response?.data?.error || 'Analysis failed. Please try again.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const resetForm = () => {
    setResumeFile(null);
    setJobDescription('');
    setAnalysisResult(null);
    setError('');
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#f59e0b';
    return '#ef4444';
  };

  const getScoreText = (score) => {
    if (score >= 80) return 'Excellent Match';
    if (score >= 60) return 'Good Match';
    if (score >= 40) return 'Fair Match';
    return 'Poor Match';
  };

  const formatProject = (text) => {
    if (!text) return text;
    const parts = text.split(/\bDescription:\s*/i);
    if (parts.length >= 2) {
      const title = parts[0].trim();
      const desc = parts.slice(1).join(' ').trim();
      return (
        <div>
          <span className="font-semibold">{title}</span>
          {desc && <span className="text-secondary"> — {desc}</span>}
        </div>
      );
    }
    return <div>{text}</div>;
  };

  const prettyLabel = (s) => {
    if (!s) return s;
    const upper = ['AWS','GCP','SQL','API','UI','UX','ML','AI'];
    if (upper.includes(s.toUpperCase())) return s.toUpperCase();
    return s.charAt(0).toUpperCase() + s.slice(1);
  };

  return (
    <div className="bg-gray-50 min-h-screen font-sans antialiased text-gray-800 p-4 sm:p-8">
      <style>{`
        .container {
          max-width: 1200px;
          margin: 0 auto;
        }
        .header {
          text-align: center;
          padding: 2rem 0;
        }
        .header h1 {
          font-weight: 700;
          color: #3b82f6;
        }
        .header p {
          color: #6b7280;
        }
        .card {
          background: white;
          border-radius: 1rem;
          box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
          border: 1px solid #e5e7eb;
          padding: 2rem;
        }
        .card-header {
          padding-bottom: 1.5rem;
          border-bottom: 1px solid #e5e7eb;
          margin-bottom: 1.5rem;
        }
        .card-body {
          padding-top: 0;
        }
        .form-group {
          margin-bottom: 1.5rem;
        }
        .form-label {
          display: block;
          font-weight: 500;
          margin-bottom: 0.5rem;
          color: #4b5563;
        }
        .form-input, .form-textarea {
          width: 100%;
          border: 1px solid #e5e7eb;
          border-radius: 0.5rem;
          padding: 0.75rem;
          font-size: 1rem;
          transition: border-color 0.2s;
          background-color: #f9fafb;
        }
        .form-input:focus, .form-textarea:focus {
          outline: none;
          border-color: #3b82f6;
        }
        .dropzone {
          border: 2px dashed #d1d5db;
          border-radius: 0.75rem;
          padding: 2rem;
          text-align: center;
          cursor: pointer;
          transition: border-color 0.2s, background-color 0.2s;
        }
        .dropzone-active {
          border-color: #3b82f6;
          background-color: #eff6ff;
        }
        .dropzone-has-file {
          border: 2px solid #10b981;
          background-color: #f0fdf4;
        }
        .btn {
          padding: 0.75rem 2rem;
          border-radius: 0.5rem;
          font-weight: 600;
          transition: background-color 0.2s, transform 0.1s;
          text-align: center;
          cursor: pointer;
        }
        .btn-primary {
          background-color: #3b82f6;
          color: white;
        }
        .btn-primary:hover:not(:disabled) {
          background-color: #2563eb;
          transform: translateY(-1px);
        }
        .btn-secondary {
          background-color: #e5e7eb;
          color: #4b5563;
        }
        .btn-secondary:hover:not(:disabled) {
          background-color: #d1d5db;
          transform: translateY(-1px);
        }
        .btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
        .alert {
          padding: 0.75rem 1.25rem;
          margin-bottom: 1rem;
          border-radius: 0.5rem;
          font-weight: 500;
        }
        .alert-error {
          background-color: #fee2e2;
          color: #b91c1c;
        }
        .alert-info {
          background-color: #dbeafe;
          color: #1e40af;
        }
        .badge {
          display: inline-block;
          padding: 0.25rem 0.75rem;
          border-radius: 9999px;
          font-size: 0.875rem;
          font-weight: 500;
        }
        .badge-success {
          background-color: #dcfce7;
          color: #15803d;
        }
        .badge-danger {
          background-color: #fee2e2;
          color: #b91c1c;
        }
        .score-circle {
          width: 150px;
          height: 150px;
          border-radius: 50%;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          position: relative;
          margin: 0 auto 1rem;
          transition: background 1s ease-in-out;
        }
        .score-circle::before {
          content: '';
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          width: 80%;
          height: 80%;
          background: white;
          border-radius: 50%;
        }
        .score-text {
          position: relative;
          z-index: 10;
          font-size: 1.5rem;
          font-weight: 700;
          color: var(--score-color);
        }
        .score-circle[style*="--score"] .score-text {
            color: var(--score-color);
        }
        .grid {
            display: grid;
        }
        .grid-cols-1 {
            grid-template-columns: repeat(1, minmax(0, 1fr));
        }
        .md\\:grid-cols-3 {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
        .lg\\:grid-cols-2 {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .gap-6 {
            gap: 1.5rem;
        }
        .flex {
            display: flex;
        }
        .flex-wrap {
            flex-wrap: wrap;
        }
        .items-center {
            align-items: center;
        }
        .justify-center {
            justify-content: center;
        }
        .space-y-2 > :not([hidden]) ~ :not([hidden]) {
            margin-top: 0.5rem;
        }
        .mr-4 {
            margin-right: 1rem;
        }
        .mt-2 {
            margin-top: 0.5rem;
        }
        .mb-2 {
            margin-bottom: 0.5rem;
        }
        .mt-6 {
            margin-top: 1.5rem;
        }
        .mb-6 {
            margin-bottom: 1.5rem;
        }
        .text-center {
            text-align: center;
        }
        .text-3xl {
            font-size: 1.875rem;
        }
        .text-2xl {
            font-size: 1.5rem;
        }
        .text-lg {
            font-size: 1.125rem;
        }
        .text-sm {
            font-size: 0.875rem;
        }
        .text-xs {
            font-size: 0.75rem;
        }
        .font-bold {
            font-weight: 700;
        }
        .font-semibold {
            font-weight: 600;
        }
        .font-medium {
            font-weight: 500;
        }
        .rounded {
            border-radius: 0.5rem;
        }
        .p-3 {
            padding: 0.75rem;
        }
        .py-4 {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        .bg-gray-50 {
            background-color: #f9fafb;
        }
        .bg-gray-50 {
            background-color: #f9fafb;
        }
        .text-primary {
            color: #3b82f6;
        }
        .text-secondary {
            color: #6b7280;
        }
        .text-muted {
            color: #9ca3af;
        }
        .text-white {
            color: white;
        }
        .footer {
            padding: 1.5rem 0;
            border-top: 1px solid #e5e7eb;
            color: #6b7280;
        }
        .px-4 {
            padding-left: 1rem;
            padding-right: 1rem;
        }
        .py-2 {
            padding-top: 0.5rem;
            padding-bottom: 0.5rem;
        }
      `}</style>
      <header className="header">
        <div className="container">
          <h1 className="text-3xl font-bold text-primary">AI Resume Analyzer</h1>
          <p className="text-secondary mt-2">
            Analyze your resume against job descriptions with AI-powered insights
          </p>
        </div>
      </header>

      <main className="container pt-8">
        {!analysisResult ? (
          <div className="card">
            <div className="card-header">
              <h2 className="text-2xl font-semibold">Resume Analysis</h2>
              <p className="text-secondary mt-2">
                Upload your resume and paste the job description to get started
              </p>
            </div>
            
            <div className="card-body">
              {error && (
                <div className="alert alert-error">
                  {error}
                </div>
              )}

              <div className="form-group">
                <label className="form-label">Upload Resume</label>
                <div
                  {...getRootProps()}
                  className={`dropzone ${isDragActive ? 'dropzone-active' : ''} ${
                    resumeFile ? 'dropzone-has-file' : ''
                  }`}
                >
                  <input {...getInputProps()} />
                  {resumeFile ? (
                    <div className="text-center">
                      <div className="text-lg font-medium text-primary mb-2">
                        ✓ {resumeFile.name}
                      </div>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={(e) => {
                          e.stopPropagation();
                          setResumeFile(null);
                        }}
                      >
                        Remove File
                      </button>
                    </div>
                  ) : (
                    <div className="text-center">
                      <div className="text-2xl mb-2">📄</div>
                      {isDragActive ? (
                        <p className="text-primary font-medium">Drop the resume here...</p>
                      ) : (
                        <>
                          <p className="text-primary font-medium mb-2">
                            Drag & drop your resume here
                          </p>
                          <p className="text-secondary text-sm">
                            or click to browse files
                          </p>
                          <p className="text-muted text-sm mt-2">
                            Supports PDF and DOCX formats
                          </p>
                        </>
                      )}
                    </div>
                  )}
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Job Description</label>
                <textarea
                  className="form-input form-textarea"
                  placeholder="Paste the job description here..."
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  rows={8}
                />
              </div>

              <div className="text-center">
                <button
                  className="btn btn-primary"
                  onClick={handleAnalyze}
                  disabled={isAnalyzing || !resumeFile || !jobDescription.trim()}
                >
                  {isAnalyzing ? 'Analyzing...' : 'Analyze Resume'}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="results-container">
            {/* Score Display */}
            <div className="card mb-6">
              <div className="card-body text-center">
                <div
                  className="score-circle"
                  style={{
                    '--score': analysisResult.overall_score,
                    '--score-color': getScoreColor(analysisResult.overall_score),
                    background: `conic-gradient(${getScoreColor(analysisResult.overall_score)} 0deg, ${getScoreColor(analysisResult.overall_score)} ${analysisResult.overall_score * 3.6}deg, #e2e8f0 ${analysisResult.overall_score * 3.6}deg, #e2e8f0 360deg)`
                  }}
                >
                  <div className="score-text">
                    {analysisResult.overall_score}%
                  </div>
                </div>
                <h2 className="text-2xl font-bold mb-2">
                  {getScoreText(analysisResult.overall_score)}
                </h2>
                <p className="text-secondary">
                  Overall match score between your resume and the job description
                </p>
              </div>
            </div>

            {/* Detailed Scores */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
              <div className="card">
                <div className="card-body text-center">
                  <div className="text-2xl font-bold text-primary mb-2">
                    {analysisResult.keyword_match_score}%
                  </div>
                  <div className="text-sm font-medium">Keyword Match</div>
                  <div className="text-xs text-secondary mt-1">
                    Skills and keywords found
                  </div>
                </div>
              </div>
              
              <div className="card">
                <div className="card-body text-center">
                  <div className="text-2xl font-bold text-primary mb-2">
                    {analysisResult.semantic_similarity}%
                  </div>
                  <div className="text-sm font-medium">Semantic Similarity</div>
                  <div className="text-xs text-secondary mt-1">
                    Overall content relevance
                  </div>
                </div>
              </div>
              
              <div className="card">
                <div className="card-body text-center">
                  <div className="text-2xl font-bold text-primary mb-2">
                    {analysisResult.experience_score ?? analysisResult.experience_relevance_score}%
                  </div>
                  <div className="text-sm font-medium">Experience Match</div>
                  <div className="text-xs text-secondary mt-1">
                    Work experience relevance
                  </div>
                </div>
              </div>
            </div>

            {/* Analysis Details */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Matched Keywords */}
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold">Matched Skills & Keywords</h3>
                  <p className="text-secondary text-sm">
                    {analysisResult.keyword_matches.length} matches found
                  </p>
                </div>
                <div className="card-body">
                  {analysisResult.keyword_matches.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {analysisResult.keyword_matches.map((keyword, index) => (
                          <span key={index} className="badge badge-success">
                            {prettyLabel(keyword)}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-muted text-center py-4">
                      No keyword matches found
                    </p>
                  )}
                </div>
              </div>

              {/* Missing Keywords */}
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold">Missing Skills</h3>
                  <p className="text-secondary text-sm">
                    Skills mentioned in job description but not in resume
                  </p>
                </div>
                <div className="card-body">
                  {analysisResult.missing_keywords.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {analysisResult.missing_keywords.map((keyword, index) => (
                          <span key={index} className="badge badge-danger">
                            {prettyLabel(keyword)}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-muted text-center py-4">
                      All required skills found!
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Resume Information */}
            <div className="card mt-6">
              <div className="card-header">
                <h3 className="text-lg font-semibold">Resume Information</h3>
              </div>
              <div className="card-body">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Contact Info */}
                  <div>
                    <h4 className="font-medium mb-3">Contact Information</h4>
                    <div className="space-y-2">
                      <div>
                        <span className="text-secondary">Name:</span>
                        <span className="ml-2 font-medium">{analysisResult.contact_info.name}</span>
                      </div>
                      <div>
                        <span className="text-secondary">Email:</span>
                        <span className="ml-2 font-medium">{analysisResult.contact_info.email}</span>
                      </div>
                      <div>
                        <span className="text-secondary">Phone:</span>
                        <span className="ml-2 font-medium">{analysisResult.contact_info.phone}</span>
                      </div>
                    </div>
                  </div>

                  {/* Skills Found */}
                  <div>
                    <h4 className="font-medium mb-3">Skills Identified</h4>
                    <div className="flex flex-wrap gap-2">
                        {analysisResult.skills_found.slice(0, 10).map((skill, index) => (
                        <span key={index} className="badge badge-success">
                          {prettyLabel(skill)}
                        </span>
                      ))}
                      {analysisResult.skills_found.length > 10 && (
                        <span className="text-muted text-sm">
                          +{analysisResult.skills_found.length - 10} more
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Projects Section */}
                {analysisResult.projects && analysisResult.projects.length > 0 && (
                  <div className="mt-6">
                    <h4 className="font-medium mb-3">Projects</h4>
                    <div className="space-y-2">
                      {analysisResult.projects.map((item, index) => (
                        <div key={index} className="text-sm text-secondary bg-gray-50 p-3 rounded">
                          {formatProject(item)}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                
                {/* Experience Section */}
                {analysisResult.experience && analysisResult.experience.length > 0 && (
                  <div className="mt-6">
                    <h4 className="font-medium mb-3">Experience</h4>
                    <div className="space-y-2">
                      {analysisResult.experience.map((item, index) => (
                        <div key={index} className="text-sm text-secondary bg-gray-50 p-3 rounded">
                          {item}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                
                {/* Education Section */}
                {analysisResult.education && analysisResult.education.length > 0 && (
                  <div className="mt-6">
                    <h4 className="font-medium mb-3">Education</h4>
                    <div className="space-y-2">
                      {analysisResult.education.map((item, index) => (
                        <div key={index} className="text-sm text-secondary bg-gray-50 p-3 rounded">
                          {item}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                
                {/* Certifications Section */}
                {analysisResult.certifications && analysisResult.certifications.length > 0 && (
                  <div className="mt-6">
                    <h4 className="font-medium mb-3">Certifications</h4>
                    <div className="space-y-2">
                      {analysisResult.certifications.map((item, index) => (
                        <div key={index} className="text-sm text-secondary bg-gray-50 p-3 rounded">
                          {item}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <h4 className="font-medium mb-3">Required Skills Found</h4>
                    <div className="flex flex-wrap gap-2">
                      {(analysisResult.required_skills_found || []).map((s, i) => (
                        <span key={i} className="badge badge-success">{prettyLabel(s)}</span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h4 className="font-medium mb-3">Missing Required Skills</h4>
                    <div className="flex flex-wrap gap-2">
                      {(analysisResult.missing_required_skills || []).map((s, i) => (
                        <span key={i} className="badge badge-danger">{prettyLabel(s)}</span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div className="text-center mt-8">
              <button
                className="btn btn-primary mr-4"
                onClick={resetForm}
              >
                Analyze Another Resume
              </button>
              <button
                className="btn btn-secondary"
                onClick={() => window.print()}
              >
                Print Results
              </button>
            </div>
          </div>
        )}
      </main>

      <footer className="footer mt-8">
        <div className="container text-center">
          <p className="text-secondary">
            AI Resume Analyzer - Powered by Natural Language Processing
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;