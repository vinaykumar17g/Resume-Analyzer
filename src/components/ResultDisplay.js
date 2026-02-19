import React from "react";
import {
  Paper,
  Typography,
  Grid,
  Chip,
  LinearProgress,
  Box,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemText,
  Tooltip,
} from "@mui/material";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import InfoIcon from "@mui/icons-material/Info";

// Helper function to filter out invalid skills
const isValidSkill = (skill) => {
  if (!skill) return false;

  // Remove numbers, currency amounts, and ranges
  const invalidPatterns = [
    /^\d+$/, // Pure numbers
    /^\d+[.,]\d+$/, // Decimal numbers
    /^\d+[–-]\d+$/, // Number ranges
    /^\$?\d{1,3}(?:,\d{3})*(?:\.\d{2})?$/, // Currency amounts
    /^\d+k$/i, // Salary shortcuts like "50k"
  ];

  // Check against invalid patterns
  if (invalidPatterns.some((pattern) => pattern.test(skill))) {
    return false;
  }

  // Remove common non-skill words
  const commonWords = [
    "ability",
    "activities",
    "advanced",
    "basic",
    "experience",
    "knowledge",
    "skills",
    "years",
    "requirements",
    "qualifications",
  ];

  if (commonWords.includes(skill.toLowerCase())) {
    return false;
  }

  return true;
};

const ScoreBar = ({ value, color }) => (
  <Box sx={{ display: "flex", alignItems: "center", width: "100%" }}>
    <Box sx={{ width: "100%", mr: 1 }}>
      <LinearProgress
        variant="determinate"
        value={value}
        sx={{
          height: 10,
          borderRadius: 5,
          backgroundColor: "#e0e0e0",
          "& .MuiLinearProgress-bar": {
            backgroundColor: color,
          },
        }}
      />
    </Box>
    <Box sx={{ minWidth: 35 }}>
      <Typography variant="body2" color="text.secondary">{`${Math.round(
        value
      )}%`}</Typography>
    </Box>
  </Box>
);

const getScoreColor = (score) => {
  if (score >= 80) return "#4caf50";
  if (score >= 60) return "#ff9800";
  return "#f44336";
};

const ResultDisplay = ({ result }) => {
  const scores = {
    overall: result.overall_score,
    required: result.required_skills_score,
    preferred: result.preferred_skills_score,
    experience: result.experience_relevance_score,
    semantic: result.semantic_similarity,
  };

  // Filter out invalid skills
  const matchedRequiredRaw = (result.required_skills_found && result.required_skills_found.length > 0)
    ? result.required_skills_found
    : (result.keyword_matches || []);
  const missingRequiredRaw = (result.missing_required_skills && result.missing_required_skills.length > 0)
    ? result.missing_required_skills
    : (result.missing_keywords || []);

  const validMissingSkills = (missingRequiredRaw || []).filter(isValidSkill);
  const validMatchedSkills = (matchedRequiredRaw || []).filter(isValidSkill);

  return (
    <Paper elevation={0} className="results-container">
      <Typography variant="h4" gutterBottom>
        Analysis Results
      </Typography>

      {/* Overall Score */}
      <Box sx={{ mb: 4 }}>
        <Typography variant="h5" gutterBottom>
          Overall Match Score: {scores.overall}%
        </Typography>
        <ScoreBar
          value={scores.overall}
          color={getScoreColor(scores.overall)}
        />
      </Box>

      {/* Detailed Scores */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={6}>
          <Typography variant="h6" gutterBottom>
            Required Skills Match
          </Typography>
          <ScoreBar
            value={scores.required}
            color={getScoreColor(scores.required)}
          />
        </Grid>
        <Grid item xs={12} md={6}>
          <Typography variant="h6" gutterBottom>
            Preferred Skills Match
          </Typography>
          <ScoreBar
            value={scores.preferred}
            color={getScoreColor(scores.preferred)}
          />
        </Grid>
      </Grid>

      {/* Skills Analysis */}
      <Accordion defaultExpanded>
        <AccordionSummary expandIcon={<ExpandMoreIcon />}>
          <Typography variant="h6">Skills Analysis</Typography>
        </AccordionSummary>
        <AccordionDetails>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle1" gutterBottom>
                <CheckCircleIcon color="success" /> Matched Required Skills
              </Typography>
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1 }}>
                {validMatchedSkills.map((skill) => (
                  <Tooltip
                    key={skill}
                    title="This skill was found in your resume"
                  >
                    <Chip
                      label={skill}
                      color="success"
                      variant="outlined"
                      sx={{
                        "& .MuiChip-label": {
                          maxWidth: "200px",
                          whiteSpace: "normal",
                          height: "auto",
                          padding: "4px 0",
                        },
                      }}
                    />
                  </Tooltip>
                ))}
              </Box>
            </Grid>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle1" gutterBottom>
                <ErrorIcon color="error" /> Missing Required Skills
              </Typography>
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1 }}>
                {validMissingSkills.map((skill) => (
                  <Tooltip
                    key={skill}
                    title="This skill is required but not found in your resume"
                  >
                    <Chip
                      label={skill}
                      color="error"
                      variant="outlined"
                      sx={{
                        "& .MuiChip-label": {
                          maxWidth: "200px",
                          whiteSpace: "normal",
                          height: "auto",
                          padding: "4px 0",
                        },
                      }}
                    />
                  </Tooltip>
                ))}
              </Box>
            </Grid>
          </Grid>
        </AccordionDetails>
      </Accordion>

      {/* Experience Analysis */}
      <Accordion>
        <AccordionSummary expandIcon={<ExpandMoreIcon />}>
          <Typography variant="h6">Experience Analysis</Typography>
        </AccordionSummary>
        <AccordionDetails>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <Typography variant="body1">
                <InfoIcon color="primary" /> Years of Experience:{" "}
                {result.years_of_experience} years
                {result.required_experience > 0 &&
                  ` (Required: ${result.required_experience} years)`}
              </Typography>
              <ScoreBar
                value={result.experience_years_score}
                color={getScoreColor(result.experience_years_score)}
              />
            </Grid>
          </Grid>
        </AccordionDetails>
      </Accordion>

      {/* Additional Information */}
      <Accordion>
        <AccordionSummary expandIcon={<ExpandMoreIcon />}>
          <Typography variant="h6">Additional Information</Typography>
        </AccordionSummary>
        <AccordionDetails>
          <List>
            <ListItem>
              <ListItemText
                primary="Contact Information"
                secondary={`${result.contact_info.name} | ${result.contact_info.email} | ${result.contact_info.phone}`}
              />
            </ListItem>
            <ListItem>
              <ListItemText
                primary="Education"
                secondary={result.education.join(", ")}
              />
            </ListItem>
            <ListItem>
              <ListItemText
                primary="Certifications"
                secondary={result.certifications.join(", ") || "None listed"}
              />
            </ListItem>
          </List>
        </AccordionDetails>
      </Accordion>
    </Paper>
  );
};

export default ResultDisplay;
