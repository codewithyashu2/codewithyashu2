import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Components
const Header = () => (
  <header className="bg-gradient-to-r from-blue-600 to-purple-700 text-white py-6 px-4 shadow-lg">
    <div className="container mx-auto">
      <h1 className="text-4xl font-bold text-center mb-2">🎯 AI Resume + Job Matcher</h1>
      <p className="text-center text-blue-100 text-lg">Intelligent matching powered by AI • Find your perfect job match</p>
    </div>
  </header>
);

const StatCard = ({ title, value, icon, color }) => (
  <div className={`bg-white rounded-xl shadow-lg p-6 border-l-4 ${color} transform hover:scale-105 transition-all duration-300`}>
    <div className="flex items-center justify-between">
      <div>
        <p className="text-gray-600 text-sm font-medium">{title}</p>
        <p className="text-3xl font-bold text-gray-900">{value}</p>
      </div>
      <span className="text-4xl">{icon}</span>
    </div>
  </div>
);

const SkillBadge = ({ skill, type = 'default' }) => {
  const colors = {
    matched: 'bg-green-100 text-green-800 border-green-200',
    missing: 'bg-red-100 text-red-800 border-red-200',
    default: 'bg-blue-100 text-blue-800 border-blue-200'
  };
  
  return (
    <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium border ${colors[type]} m-1`}>
      {skill}
    </span>
  );
};

const MatchCard = ({ match, job, onViewDetails }) => (
  <div className="bg-white rounded-xl shadow-lg p-6 border hover:shadow-xl transition-all duration-300">
    <div className="flex justify-between items-start mb-4">
      <div>
        <h3 className="text-xl font-bold text-gray-900">{job.title}</h3>
        <p className="text-gray-600">{job.company}</p>
      </div>
      <div className="text-right">
        <div className={`text-2xl font-bold ${
          match.match_score >= 80 ? 'text-green-600' : 
          match.match_score >= 60 ? 'text-yellow-600' : 'text-red-600'
        }`}>
          {match.match_score.toFixed(1)}%
        </div>
        <p className="text-sm text-gray-500">Match Score</p>
      </div>
    </div>
    
    <div className="mb-4">
      <p className="text-sm text-gray-600 mb-2">Key Skills Match:</p>
      <div className="flex flex-wrap">
        {match.skill_match.matched_skills.slice(0, 5).map((skill, index) => (
          <SkillBadge key={index} skill={skill} type="matched" />
        ))}
        {match.skill_match.matched_skills.length > 5 && (
          <span className="text-sm text-gray-500 m-1">+{match.skill_match.matched_skills.length - 5} more</span>
        )}
      </div>
    </div>
    
    <button
      onClick={() => onViewDetails(match, job)}
      className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors font-medium"
    >
      View Detailed Analysis
    </button>
  </div>
);

const RecommendationCard = ({ recommendations }) => (
  <div className="bg-gradient-to-br from-purple-50 to-blue-50 rounded-xl p-6 border border-purple-200">
    <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
      <span className="mr-2">💡</span>
      AI Recommendations for You
    </h3>
    <ul className="space-y-3">
      {recommendations.map((rec, index) => (
        <li key={index} className="flex items-start">
          <span className="text-purple-600 mr-3 mt-1">▶</span>
          <span className="text-gray-700">{rec.replace('•', '').trim()}</span>
        </li>
      ))}
    </ul>
  </div>
);

const FileUpload = ({ onFileUpload, isUploading }) => {
  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      onFileUpload(file);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-8 border-2 border-dashed border-gray-300 hover:border-blue-400 transition-colors">
      <div className="text-center">
        <div className="text-6xl mb-4">📄</div>
        <h3 className="text-xl font-bold text-gray-900 mb-2">Upload Your Resume</h3>
        <p className="text-gray-600 mb-6">Support for PDF, DOCX, and TXT files</p>
        
        <label className="cursor-pointer">
          <input
            type="file"
            className="hidden"
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            disabled={isUploading}
          />
          <span className={`inline-block px-8 py-3 rounded-lg font-medium transition-colors ${
            isUploading 
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed' 
              : 'bg-blue-600 text-white hover:bg-blue-700'
          }`}>
            {isUploading ? 'Analyzing...' : 'Choose File'}
          </span>
        </label>
      </div>
    </div>
  );
};

const JobForm = ({ onJobCreate, isCreating }) => {
  const [jobData, setJobData] = useState({
    title: '',
    company: '',
    content: ''
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    if (jobData.title && jobData.company && jobData.content) {
      onJobCreate(jobData);
      setJobData({ title: '', company: '', content: '' });
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6">
      <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
        <span className="mr-2">💼</span>
        Add Job Description
      </h3>
      
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Job Title</label>
          <input
            type="text"
            value={jobData.title}
            onChange={(e) => setJobData({...jobData, title: e.target.value})}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            placeholder="e.g., Senior Software Engineer"
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Company</label>
          <input
            type="text"
            value={jobData.company}
            onChange={(e) => setJobData({...jobData, company: e.target.value})}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            placeholder="e.g., Google, Microsoft, Meta"
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Job Description</label>
          <textarea
            value={jobData.content}
            onChange={(e) => setJobData({...jobData, content: e.target.value})}
            rows={8}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            placeholder="Paste the complete job description here including requirements, responsibilities, and qualifications..."
            required
          />
        </div>
        
        <button
          type="submit"
          disabled={isCreating}
          className={`w-full py-3 px-4 rounded-lg font-medium transition-colors ${
            isCreating 
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
              : 'bg-green-600 text-white hover:bg-green-700'
          }`}
        >
          {isCreating ? 'Analyzing Job...' : 'Add Job Description'}
        </button>
      </form>
    </div>
  );
};

const DetailModal = ({ isOpen, onClose, match, job }) => {
  if (!isOpen || !match || !job) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">{job.title}</h2>
              <p className="text-gray-600">{job.company}</p>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 text-2xl"
            >
              ×
            </button>
          </div>

          <div className="grid md:grid-cols-2 gap-6 mb-6">
            <div className="bg-gradient-to-br from-green-50 to-blue-50 rounded-lg p-6">
              <h3 className="text-lg font-bold text-gray-900 mb-3">📊 Match Analysis</h3>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span>Overall Match:</span>
                  <span className="font-bold text-blue-600">{match.match_score.toFixed(1)}%</span>
                </div>
                <div className="flex justify-between">
                  <span>Skill Match:</span>
                  <span className="font-bold text-green-600">{match.skill_match.skill_match_ratio.toFixed(1)}%</span>
                </div>
                <div className="flex justify-between">
                  <span>Text Similarity:</span>
                  <span className="font-bold text-purple-600">{match.skill_match.text_similarity.toFixed(1)}%</span>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-orange-50 to-red-50 rounded-lg p-6">
              <h3 className="text-lg font-bold text-gray-900 mb-3">🎯 Quick Stats</h3>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span>Skills Matched:</span>
                  <span className="font-bold text-green-600">{match.skill_match.matched_skills.length}</span>
                </div>
                <div className="flex justify-between">
                  <span>Skills Missing:</span>
                  <span className="font-bold text-red-600">{match.skill_match.missing_skills.length}</span>
                </div>
                <div className="flex justify-between">
                  <span>Total Job Requirements:</span>
                  <span className="font-bold text-gray-600">{job.required_skills.length}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6 mb-6">
            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-3 text-green-700">✅ Matched Skills</h3>
              <div className="flex flex-wrap max-h-32 overflow-y-auto">
                {match.skill_match.matched_skills.map((skill, index) => (
                  <SkillBadge key={index} skill={skill} type="matched" />
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-3 text-red-700">❌ Missing Skills</h3>
              <div className="flex flex-wrap max-h-32 overflow-y-auto">
                {match.skill_match.missing_skills.map((skill, index) => (
                  <SkillBadge key={index} skill={skill} type="missing" />
                ))}
              </div>
            </div>
          </div>

          <RecommendationCard recommendations={match.recommendations} />
        </div>
      </div>
    </div>
  );
};

const App = () => {
  // State management
  const [activeTab, setActiveTab] = useState('upload');
  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [matches, setMatches] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [selectedResume, setSelectedResume] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isCreatingJob, setIsCreatingJob] = useState(false);
  const [isMatching, setIsMatching] = useState(false);
  const [modalData, setModalData] = useState({ isOpen: false, match: null, job: null });
  const [notification, setNotification] = useState(null);

  // Fetch data functions
  const fetchResumes = async () => {
    try {
      const response = await axios.get(`${API}/resumes`);
      setResumes(response.data);
    } catch (error) {
      console.error('Error fetching resumes:', error);
    }
  };

  const fetchJobs = async () => {
    try {
      const response = await axios.get(`${API}/jobs`);
      setJobs(response.data);
    } catch (error) {
      console.error('Error fetching jobs:', error);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get(`${API}/analytics`);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Error fetching analytics:', error);
    }
  };

  const fetchMatches = async (resumeId) => {
    try {
      const response = await axios.get(`${API}/matches/${resumeId}`);
      setMatches(response.data);
    } catch (error) {
      console.error('Error fetching matches:', error);
    }
  };

  // Event handlers
  const showNotification = (message, type = 'success') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const handleFileUpload = async (file) => {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      
      const response = await axios.post(`${API}/resumes/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      showNotification(`Resume "${file.name}" analyzed successfully!`);
      await fetchResumes();
      await fetchAnalytics();
      setActiveTab('resumes');
    } catch (error) {
      showNotification('Error uploading resume. Please try again.', 'error');
      console.error('Error uploading resume:', error);
    } finally {
      setIsUploading(false);
    }
  };

  const handleJobCreate = async (jobData) => {
    setIsCreatingJob(true);
    try {
      await axios.post(`${API}/jobs`, jobData);
      showNotification(`Job "${jobData.title}" added successfully!`);
      await fetchJobs();
      await fetchAnalytics();
    } catch (error) {
      showNotification('Error creating job. Please try again.', 'error');
      console.error('Error creating job:', error);
    } finally {
      setIsCreatingJob(false);
    }
  };

  const handleMatch = async (resumeId) => {
    setIsMatching(true);
    setSelectedResume(resumeId);
    try {
      // Match with all available jobs
      const matchPromises = jobs.map(job => 
        axios.post(`${API}/match/${resumeId}/${job.id}`)
      );
      
      await Promise.all(matchPromises);
      await fetchMatches(resumeId);
      showNotification('Resume matched with all jobs successfully!');
      setActiveTab('matches');
    } catch (error) {
      showNotification('Error matching resume with jobs.', 'error');
      console.error('Error matching:', error);
    } finally {
      setIsMatching(false);
    }
  };

  const openModal = (match, job) => {
    setModalData({ isOpen: true, match, job });
  };

  const closeModal = () => {
    setModalData({ isOpen: false, match: null, job: null });
  };

  // Load initial data
  useEffect(() => {
    fetchResumes();
    fetchJobs();
    fetchAnalytics();
  }, []);

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      
      {/* Notification */}
      {notification && (
        <div className={`fixed top-4 right-4 z-50 px-6 py-4 rounded-lg shadow-lg ${
          notification.type === 'error' ? 'bg-red-500' : 'bg-green-500'
        } text-white`}>
          {notification.message}
        </div>
      )}

      <div className="container mx-auto px-4 py-8">
        {/* Analytics Dashboard */}
        {analytics && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <StatCard 
              title="Total Resumes" 
              value={analytics.total_resumes} 
              icon="📄" 
              color="border-blue-500"
            />
            <StatCard 
              title="Job Descriptions" 
              value={analytics.total_jobs} 
              icon="💼" 
              color="border-green-500"
            />
            <StatCard 
              title="Avg Match Score" 
              value={`${analytics.avg_match_score.toFixed(1)}%`} 
              icon="🎯" 
              color="border-purple-500"
            />
            <StatCard 
              title="Top Skills" 
              value={analytics.top_skills.length} 
              icon="⚡" 
              color="border-orange-500"
            />
          </div>
        )}

        {/* Tab Navigation */}
        <div className="bg-white rounded-xl shadow-lg mb-8">
          <div className="border-b">
            <nav className="flex space-x-8 px-6">
              {[
                { id: 'upload', label: 'Upload Resume', icon: '📤' },
                { id: 'resumes', label: 'My Resumes', icon: '📄' },
                { id: 'jobs', label: 'Job Descriptions', icon: '💼' },
                { id: 'matches', label: 'Match Results', icon: '🎯' }
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`py-4 px-2 border-b-2 font-medium text-sm ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <span className="mr-2">{tab.icon}</span>
                  {tab.label}
                </button>
              ))}
            </nav>
          </div>

          <div className="p-6">
            {/* Upload Tab */}
            {activeTab === 'upload' && (
              <FileUpload onFileUpload={handleFileUpload} isUploading={isUploading} />
            )}

            {/* Resumes Tab */}
            {activeTab === 'resumes' && (
              <div>
                <h2 className="text-2xl font-bold text-gray-900 mb-6">Your Resumes ({resumes.length})</h2>
                <div className="grid gap-6">
                  {resumes.map(resume => (
                    <div key={resume.id} className="bg-gray-50 rounded-lg p-6 border">
                      <div className="flex justify-between items-start mb-4">
                        <div>
                          <h3 className="text-lg font-bold text-gray-900">{resume.filename}</h3>
                          <p className="text-gray-600">Uploaded: {new Date(resume.created_at).toLocaleDateString()}</p>
                        </div>
                        <button
                          onClick={() => handleMatch(resume.id)}
                          disabled={isMatching || jobs.length === 0}
                          className={`px-6 py-2 rounded-lg font-medium ${
                            isMatching || jobs.length === 0
                              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                              : 'bg-blue-600 text-white hover:bg-blue-700'
                          }`}
                        >
                          {isMatching && selectedResume === resume.id ? 'Matching...' : 'Match with Jobs'}
                        </button>
                      </div>
                      
                      <div className="mb-4">
                        <p className="text-sm text-gray-600 mb-2">Extracted Skills:</p>
                        <div className="flex flex-wrap">
                          {resume.skills.slice(0, 10).map((skill, index) => (
                            <SkillBadge key={index} skill={skill} />
                          ))}
                          {resume.skills.length > 10 && (
                            <span className="text-sm text-gray-500 m-1">+{resume.skills.length - 10} more</span>
                          )}
                        </div>
                      </div>
                      
                      {resume.parsed_data.summary && (
                        <div className="bg-blue-50 rounded-lg p-4 border-l-4 border-blue-500">
                          <p className="text-sm text-gray-700">{resume.parsed_data.summary}</p>
                        </div>
                      )}
                    </div>
                  ))}
                  
                  {resumes.length === 0 && (
                    <div className="text-center py-12">
                      <div className="text-6xl mb-4">📄</div>
                      <h3 className="text-xl font-medium text-gray-900 mb-2">No resumes uploaded yet</h3>
                      <p className="text-gray-600">Upload your first resume to get started with AI matching!</p>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Jobs Tab */}
            {activeTab === 'jobs' && (
              <div className="grid lg:grid-cols-2 gap-8">
                <JobForm onJobCreate={handleJobCreate} isCreating={isCreatingJob} />
                
                <div>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">Job Descriptions ({jobs.length})</h3>
                  <div className="space-y-4 max-h-96 overflow-y-auto">
                    {jobs.map(job => (
                      <div key={job.id} className="bg-gray-50 rounded-lg p-4 border">
                        <h4 className="font-bold text-gray-900">{job.title}</h4>
                        <p className="text-gray-600">{job.company}</p>
                        <div className="mt-2">
                          <p className="text-xs text-gray-500 mb-1">Required Skills:</p>
                          <div className="flex flex-wrap">
                            {job.required_skills.slice(0, 5).map((skill, index) => (
                              <SkillBadge key={index} skill={skill} />
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Matches Tab */}
            {activeTab === 'matches' && (
              <div>
                <h2 className="text-2xl font-bold text-gray-900 mb-6">Match Results ({matches.length})</h2>
                <div className="grid gap-6">
                  {matches.map(({ match, job }) => (
                    <MatchCard
                      key={match.id}
                      match={match}
                      job={job}
                      onViewDetails={openModal}
                    />
                  ))}
                  
                  {matches.length === 0 && (
                    <div className="text-center py-12">
                      <div className="text-6xl mb-4">🎯</div>
                      <h3 className="text-xl font-medium text-gray-900 mb-2">No matches yet</h3>
                      <p className="text-gray-600">Upload a resume and add job descriptions to see AI-powered matches!</p>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Detail Modal */}
      <DetailModal
        isOpen={modalData.isOpen}
        onClose={closeModal}
        match={modalData.match}
        job={modalData.job}
      />
    </div>
  );
};

export default App;