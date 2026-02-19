import React, { useState } from "react";
import {
  Button,
  TextField,
  Paper,
  Typography,
  Box,
  CircularProgress,
} from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";

const FileUpload = ({ onAnalysisComplete, onError, onAnalysisStart }) => {
  const [file, setFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [uploading, setUploading] = useState(false);

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    if (
      selectedFile &&
      (selectedFile.type === "application/pdf" ||
        selectedFile.type ===
          "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    ) {
      setFile(selectedFile);
    } else {
      onError("Please upload a PDF or DOCX file");
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!file) {
      onError("Please select a resume file");
      return;
    }
    if (!jobDescription.trim()) {
      onError("Please enter a job description");
      return;
    }

    const formData = new FormData();
    formData.append("resume", file);
    formData.append("job_description", jobDescription);

    setUploading(true);
    onAnalysisStart();

    try {
      const response = await fetch("http://localhost:5000/api/analyze", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || "Analysis failed");
      }

      const result = await response.json();
      onAnalysisComplete(result);
    } catch (error) {
      onError(error.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <Paper elevation={0} className="upload-container">
      <form onSubmit={handleSubmit}>
        <Box className="file-input-container">
          <input
            type="file"
            accept=".pdf,.docx"
            onChange={handleFileChange}
            style={{ display: "none" }}
            id="resume-file-input"
          />
          <label htmlFor="resume-file-input">
            <Button
              variant="outlined"
              component="span"
              startIcon={<CloudUploadIcon />}
              className="upload-button"
            >
              {file ? file.name : "Upload Resume (PDF/DOCX)"}
            </Button>
          </label>
        </Box>

        <TextField
          multiline
          rows={4}
          variant="outlined"
          placeholder="Paste the job description here..."
          value={jobDescription}
          onChange={(e) => setJobDescription(e.target.value)}
          fullWidth
          className="job-description-input"
        />

        <Button
          type="submit"
          variant="contained"
          color="primary"
          disabled={!file || !jobDescription.trim() || uploading}
          className="analyze-button"
        >
          {uploading ? <CircularProgress size={24} /> : "Analyze Resume"}
        </Button>
      </form>
    </Paper>
  );
};

export default FileUpload;
