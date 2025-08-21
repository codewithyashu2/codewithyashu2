from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None
import docx
import io
import re
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import nltk
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except:
    pass

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="AI Resume + Job Matcher", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Initialize AI Chat
ai_chat = LlmChat(
    api_key=os.environ.get('EMERGENT_LLM_KEY'),
    session_id="resume_matcher",
    system_message="You are an expert HR assistant specialized in analyzing resumes and job descriptions. Provide detailed, actionable insights."
).with_model("openai", "gpt-4o-mini")

# Define Models
class Resume(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    content: str
    parsed_data: Dict[str, Any] = Field(default_factory=dict)
    skills: List[str] = Field(default_factory=list)
    experience: str = ""
    education: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

class JobDescription(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    company: str
    content: str
    required_skills: List[str] = Field(default_factory=list)
    experience_required: str = ""
    education_required: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

class JobDescriptionCreate(BaseModel):
    title: str
    company: str
    content: str

class MatchResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    resume_id: str
    job_id: str
    match_score: float
    skill_match: Dict[str, Any]
    recommendations: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class AnalysisResult(BaseModel):
    total_resumes: int
    total_jobs: int
    avg_match_score: float
    top_skills: List[str]
    skill_gaps: List[str]

# Text Processing Utilities
def extract_text_from_pdf(file_content: bytes) -> str:
    if PyPDF2 is None:
        raise HTTPException(status_code=400, detail="PDF processing not available")
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading PDF: {str(e)}")

def extract_text_from_docx(file_content: bytes) -> str:
    try:
        doc = docx.Document(io.BytesIO(file_content))
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading DOCX: {str(e)}")

async def extract_skills_with_ai(text: str, document_type: str = "resume") -> Dict[str, Any]:
    """Extract skills and key information using AI"""
    prompt = f"""
    Analyze this {document_type} and extract the following information in JSON format:
    
    {text}
    
    Please return ONLY a valid JSON object with these fields:
    {{
        "skills": ["list of technical and soft skills"],
        "experience": "experience level or years",
        "education": "education background",
        "summary": "brief professional summary"
    }}
    """
    
    try:
        user_message = UserMessage(text=prompt)
        response = await ai_chat.send_message(user_message)
        
        # Extract JSON from response
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        if json_start != -1 and json_end != -1:
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        else:
            # Fallback to basic extraction
            return {
                "skills": extract_skills_basic(text),
                "experience": "Not specified",
                "education": "Not specified",
                "summary": "Analysis unavailable"
            }
    except Exception as e:
        return {
            "skills": extract_skills_basic(text),
            "experience": "Not specified", 
            "education": "Not specified",
            "summary": "Analysis unavailable"
        }

def extract_skills_basic(text: str) -> List[str]:
    """Basic skill extraction fallback"""
    common_skills = [
        'python', 'javascript', 'java', 'react', 'node.js', 'sql', 'aws', 'docker',
        'kubernetes', 'git', 'machine learning', 'data science', 'tensorflow',
        'pytorch', 'pandas', 'numpy', 'fastapi', 'flask', 'django', 'mongodb',
        'postgresql', 'redis', 'elasticsearch', 'apache spark', 'hadoop',
        'communication', 'leadership', 'problem solving', 'teamwork'
    ]
    
    text_lower = text.lower()
    found_skills = []
    
    for skill in common_skills:
        if skill.lower() in text_lower:
            found_skills.append(skill)
    
    return found_skills[:15]  # Limit to top 15 skills

def calculate_match_score(resume_skills: List[str], job_skills: List[str], 
                         resume_text: str, job_text: str) -> Dict[str, Any]:
    """Calculate comprehensive match score between resume and job"""
    
    # Skill matching
    resume_skills_lower = [skill.lower() for skill in resume_skills]
    job_skills_lower = [skill.lower() for skill in job_skills]
    
    matched_skills = []
    missing_skills = []
    
    for job_skill in job_skills_lower:
        if job_skill in resume_skills_lower:
            matched_skills.append(job_skill)
        else:
            missing_skills.append(job_skill)
    
    skill_match_ratio = len(matched_skills) / len(job_skills_lower) if job_skills_lower else 0
    
    # Text similarity using TF-IDF
    try:
        vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
        tfidf_matrix = vectorizer.fit_transform([resume_text, job_text])
        cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        text_similarity = cosine_sim[0][0]
    except:
        text_similarity = 0.5
    
    # Combined score (70% skill match + 30% text similarity)
    overall_score = (skill_match_ratio * 0.7) + (text_similarity * 0.3)
    
    return {
        "overall_score": min(overall_score * 100, 100),  # Cap at 100%
        "skill_match_ratio": skill_match_ratio * 100,
        "text_similarity": text_similarity * 100,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills[:10]  # Top 10 missing skills
    }

async def generate_recommendations(match_data: Dict[str, Any]) -> List[str]:
    """Generate AI-powered recommendations for improvement"""
    prompt = f"""
    Based on this job match analysis, provide 5 specific, actionable recommendations for the candidate:
    
    Match Score: {match_data['overall_score']:.1f}%
    Matched Skills: {match_data['matched_skills']}
    Missing Skills: {match_data['missing_skills']}
    
    Provide recommendations as a simple list, one per line, starting each with "•"
    """
    
    try:
        user_message = UserMessage(text=prompt)
        response = await ai_chat.send_message(user_message)
        
        recommendations = []
        for line in response.split('\n'):
            if line.strip().startswith('•'):
                recommendations.append(line.strip())
        
        return recommendations[:5] if recommendations else [
            "• Focus on developing the missing technical skills identified in the analysis",
            "• Add relevant projects showcasing your experience with required technologies", 
            "• Highlight transferable skills that align with job requirements",
            "• Consider obtaining certifications in key areas where you lack experience",
            "• Tailor your resume keywords to better match the job description"
        ]
    except:
        return [
            "• Focus on developing the missing technical skills identified in the analysis",
            "• Add relevant projects showcasing your experience with required technologies", 
            "• Highlight transferable skills that align with job requirements",
            "• Consider obtaining certifications in key areas where you lack experience",
            "• Tailor your resume keywords to better match the job description"
        ]

# API Routes
@api_router.get("/")
async def root():
    return {"message": "AI Resume + Job Matcher API", "version": "1.0.0"}

@api_router.post("/resumes/upload")
async def upload_resume(file: UploadFile = File(...)):
    """Upload and analyze a resume"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check file type
    if not (file.filename.endswith('.pdf') or file.filename.endswith('.docx') or file.filename.endswith('.txt')):
        raise HTTPException(status_code=400, detail="Only PDF, DOCX, and TXT files are supported")
    
    try:
        content = await file.read()
        
        # Extract text based on file type
        if file.filename.endswith('.pdf'):
            text_content = extract_text_from_pdf(content)
        elif file.filename.endswith('.docx'):
            text_content = extract_text_from_docx(content)
        else:  # .txt
            text_content = content.decode('utf-8')
        
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from file")
        
        # Analyze with AI
        analysis = await extract_skills_with_ai(text_content, "resume")
        
        # Create resume object
        resume = Resume(
            filename=file.filename,
            content=text_content,
            parsed_data=analysis,
            skills=analysis.get('skills', []),
            experience=analysis.get('experience', ''),
            education=analysis.get('education', '')
        )
        
        # Save to database
        await db.resumes.insert_one(resume.dict())
        
        return {
            "id": resume.id,
            "filename": resume.filename,
            "analysis": analysis,
            "message": "Resume uploaded and analyzed successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing resume: {str(e)}")

@api_router.post("/jobs", response_model=JobDescription)
async def create_job(job_data: JobDescriptionCreate):
    """Create and analyze a job description"""
    try:
        # Analyze job description with AI
        analysis = await extract_skills_with_ai(job_data.content, "job description")
        
        job = JobDescription(
            title=job_data.title,
            company=job_data.company,
            content=job_data.content,
            required_skills=analysis.get('skills', []),
            experience_required=analysis.get('experience', ''),
            education_required=analysis.get('education', '')
        )
        
        await db.jobs.insert_one(job.dict())
        return job
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating job: {str(e)}")

@api_router.get("/resumes", response_model=List[Resume])
async def get_resumes():
    """Get all resumes"""
    resumes = await db.resumes.find().to_list(1000)
    return [Resume(**resume) for resume in resumes]

@api_router.get("/jobs", response_model=List[JobDescription])
async def get_jobs():
    """Get all job descriptions"""
    jobs = await db.jobs.find().to_list(1000)
    return [JobDescription(**job) for job in jobs]

@api_router.post("/match/{resume_id}/{job_id}")
async def match_resume_job(resume_id: str, job_id: str):
    """Match a specific resume with a job description"""
    try:
        # Get resume and job from database
        resume = await db.resumes.find_one({"id": resume_id})
        job = await db.jobs.find_one({"id": job_id})
        
        if not resume or not job:
            raise HTTPException(status_code=404, detail="Resume or job not found")
        
        # Calculate match score
        match_data = calculate_match_score(
            resume['skills'], 
            job['required_skills'],
            resume['content'],
            job['content']
        )
        
        # Generate recommendations
        recommendations = await generate_recommendations(match_data)
        
        # Create match result
        match_result = MatchResult(
            resume_id=resume_id,
            job_id=job_id,
            match_score=match_data['overall_score'],
            skill_match=match_data,
            recommendations=recommendations
        )
        
        # Save to database
        await db.matches.insert_one(match_result.dict())
        
        return {
            "match_result": match_result,
            "resume": {
                "id": resume['id'],
                "filename": resume['filename'],
                "skills": resume['skills']
            },
            "job": {
                "id": job['id'], 
                "title": job['title'],
                "company": job['company'],
                "required_skills": job['required_skills']
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error matching resume and job: {str(e)}")

@api_router.get("/matches/{resume_id}")
async def get_matches_for_resume(resume_id: str):
    """Get all matches for a specific resume"""
    matches = await db.matches.find({"resume_id": resume_id}).to_list(1000)
    
    result = []
    for match in matches:
        job = await db.jobs.find_one({"id": match['job_id']})
        if job:
            result.append({
                "match": MatchResult(**match),
                "job": JobDescription(**job)
            })
    
    return sorted(result, key=lambda x: x['match'].match_score, reverse=True)

@api_router.get("/analytics")
async def get_analytics():
    """Get comprehensive analytics"""
    try:
        total_resumes = await db.resumes.count_documents({})
        total_jobs = await db.jobs.count_documents({})
        
        # Get all matches to calculate average score
        matches = await db.matches.find().to_list(1000)
        avg_score = sum(match['match_score'] for match in matches) / len(matches) if matches else 0
        
        # Get top skills from all resumes
        all_skills = []
        resumes = await db.resumes.find().to_list(1000)
        for resume in resumes:
            all_skills.extend(resume.get('skills', []))
        
        # Count skill frequency
        skill_counts = {}
        for skill in all_skills:
            skill_counts[skill] = skill_counts.get(skill, 0) + 1
        
        top_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return AnalysisResult(
            total_resumes=total_resumes,
            total_jobs=total_jobs,
            avg_match_score=avg_score,
            top_skills=[skill[0] for skill in top_skills],
            skill_gaps=["AI/Machine Learning", "Cloud Computing", "DevOps", "Data Science", "Cybersecurity"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating analytics: {str(e)}")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()