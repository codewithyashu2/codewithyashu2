#!/usr/bin/env python3
"""
AI Resume + Job Matcher Backend API Testing
Tests all backend endpoints comprehensively
"""

import requests
import json
import sys
import io
from datetime import datetime

class AIResumeMatcherTester:
    def __init__(self, base_url="https://ai-college-final.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_resume_id = None
        self.created_job_id = None

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def test_api_root(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"- Message: {data.get('message', 'N/A')}, Version: {data.get('version', 'N/A')}"
            else:
                details = f"- Status: {response.status_code}"
                
            return self.log_test("API Root Endpoint", success, details)
        except Exception as e:
            return self.log_test("API Root Endpoint", False, f"- Error: {str(e)}")

    def test_analytics_endpoint(self):
        """Test the analytics endpoint"""
        try:
            response = requests.get(f"{self.api_url}/analytics", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"- Resumes: {data.get('total_resumes', 0)}, Jobs: {data.get('total_jobs', 0)}, Avg Score: {data.get('avg_match_score', 0):.1f}%"
            else:
                details = f"- Status: {response.status_code}"
                
            return self.log_test("Analytics Endpoint", success, details)
        except Exception as e:
            return self.log_test("Analytics Endpoint", False, f"- Error: {str(e)}")

    def test_resume_upload(self):
        """Test resume upload endpoint with a sample text file"""
        try:
            # Create a sample resume content
            sample_resume = """
John Doe
Software Engineer

EXPERIENCE:
- 5 years of experience in Python, JavaScript, React, Node.js
- Worked with AWS, Docker, Kubernetes
- Experience with MongoDB, PostgreSQL
- Machine Learning and Data Science projects
- Strong problem-solving and communication skills

EDUCATION:
- Bachelor's in Computer Science
- Master's in Software Engineering

SKILLS:
Python, JavaScript, React, Node.js, AWS, Docker, Kubernetes, MongoDB, PostgreSQL, 
Machine Learning, TensorFlow, pandas, numpy, Git, FastAPI, Flask, Django
"""
            
            # Create file-like object
            files = {
                'file': ('test_resume.txt', io.StringIO(sample_resume), 'text/plain')
            }
            
            response = requests.post(f"{self.api_url}/resumes/upload", files=files, timeout=30)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                self.created_resume_id = data.get('id')
                skills_count = len(data.get('analysis', {}).get('skills', []))
                details = f"- Resume ID: {self.created_resume_id[:8]}..., Skills extracted: {skills_count}"
            else:
                try:
                    error_data = response.json()
                    details = f"- Status: {response.status_code}, Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details = f"- Status: {response.status_code}, Response: {response.text[:100]}"
                
            return self.log_test("Resume Upload", success, details)
        except Exception as e:
            return self.log_test("Resume Upload", False, f"- Error: {str(e)}")

    def test_job_creation(self):
        """Test job creation endpoint"""
        try:
            job_data = {
                "title": "Senior Python Developer",
                "company": "TechCorp Inc",
                "content": """
We are looking for a Senior Python Developer with the following requirements:

REQUIRED SKILLS:
- 5+ years of Python development experience
- Strong experience with FastAPI, Django, or Flask
- Experience with React and JavaScript
- Knowledge of AWS cloud services
- Experience with Docker and Kubernetes
- Database experience with MongoDB and PostgreSQL
- Machine Learning experience preferred
- Strong problem-solving skills
- Excellent communication abilities

RESPONSIBILITIES:
- Develop and maintain Python applications
- Work with cross-functional teams
- Design scalable systems
- Mentor junior developers

QUALIFICATIONS:
- Bachelor's degree in Computer Science or related field
- 5+ years of professional software development experience
"""
            }
            
            response = requests.post(f"{self.api_url}/jobs", json=job_data, timeout=30)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                self.created_job_id = data.get('id')
                skills_count = len(data.get('required_skills', []))
                details = f"- Job ID: {self.created_job_id[:8]}..., Skills extracted: {skills_count}"
            else:
                try:
                    error_data = response.json()
                    details = f"- Status: {response.status_code}, Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details = f"- Status: {response.status_code}, Response: {response.text[:100]}"
                
            return self.log_test("Job Creation", success, details)
        except Exception as e:
            return self.log_test("Job Creation", False, f"- Error: {str(e)}")

    def test_get_resumes(self):
        """Test get all resumes endpoint"""
        try:
            response = requests.get(f"{self.api_url}/resumes", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"- Found {len(data)} resumes"
            else:
                details = f"- Status: {response.status_code}"
                
            return self.log_test("Get Resumes", success, details)
        except Exception as e:
            return self.log_test("Get Resumes", False, f"- Error: {str(e)}")

    def test_get_jobs(self):
        """Test get all jobs endpoint"""
        try:
            response = requests.get(f"{self.api_url}/jobs", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"- Found {len(data)} jobs"
            else:
                details = f"- Status: {response.status_code}"
                
            return self.log_test("Get Jobs", success, details)
        except Exception as e:
            return self.log_test("Get Jobs", False, f"- Error: {str(e)}")

    def test_match_generation(self):
        """Test match generation between resume and job"""
        if not self.created_resume_id or not self.created_job_id:
            return self.log_test("Match Generation", False, "- Missing resume or job ID from previous tests")
        
        try:
            response = requests.post(
                f"{self.api_url}/match/{self.created_resume_id}/{self.created_job_id}", 
                timeout=45  # AI processing can take time
            )
            success = response.status_code == 200
            
            if success:
                data = response.json()
                match_score = data.get('match_result', {}).get('match_score', 0)
                matched_skills = len(data.get('match_result', {}).get('skill_match', {}).get('matched_skills', []))
                recommendations = len(data.get('match_result', {}).get('recommendations', []))
                details = f"- Score: {match_score:.1f}%, Matched Skills: {matched_skills}, Recommendations: {recommendations}"
            else:
                try:
                    error_data = response.json()
                    details = f"- Status: {response.status_code}, Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details = f"- Status: {response.status_code}, Response: {response.text[:100]}"
                
            return self.log_test("Match Generation", success, details)
        except Exception as e:
            return self.log_test("Match Generation", False, f"- Error: {str(e)}")

    def test_get_matches(self):
        """Test get matches for resume endpoint"""
        if not self.created_resume_id:
            return self.log_test("Get Matches", False, "- Missing resume ID from previous tests")
        
        try:
            response = requests.get(f"{self.api_url}/matches/{self.created_resume_id}", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"- Found {len(data)} matches for resume"
            else:
                details = f"- Status: {response.status_code}"
                
            return self.log_test("Get Matches", success, details)
        except Exception as e:
            return self.log_test("Get Matches", False, f"- Error: {str(e)}")

    def test_invalid_endpoints(self):
        """Test error handling for invalid endpoints"""
        try:
            # Test non-existent endpoint
            response = requests.get(f"{self.api_url}/nonexistent", timeout=10)
            success = response.status_code == 404
            
            return self.log_test("Invalid Endpoint Handling", success, f"- Status: {response.status_code}")
        except Exception as e:
            return self.log_test("Invalid Endpoint Handling", False, f"- Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend API tests"""
        print("🚀 Starting AI Resume + Job Matcher Backend API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test basic endpoints
        self.test_api_root()
        self.test_analytics_endpoint()
        
        # Test CRUD operations
        self.test_resume_upload()
        self.test_job_creation()
        self.test_get_resumes()
        self.test_get_jobs()
        
        # Test AI matching functionality
        self.test_match_generation()
        self.test_get_matches()
        
        # Test error handling
        self.test_invalid_endpoints()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed! Backend API is working correctly.")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed. Please check the issues above.")
            return 1

def main():
    """Main function to run all tests"""
    tester = AIResumeMatcherTester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())