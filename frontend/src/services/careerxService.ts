import { apiDownloadBlob, apiRequest, apiUpload } from "./apiClient";
import type {
  AdminContentItem,
  AdminPlatformAnalytics,
  AdminQuestionItem,
  AdminQuizItem,
  AdminStudentItem,
  AISkillRoadmap,
  AssessmentCatalogResponse,
  ATSAnalysisReport,
  ChallengeSubmitResult,
  CodeRunResponse,
  CodingLanguage,
  CodingProblemDetail,
  CodingProblemSummary,
  CodingSubmission,
  DailyTask,
  DailyTaskCreatePayload,
  DashboardSummary,
  FullAnalytics,
  GamificationOverview,
  InterviewDifficulty,
  InterviewSession,
  InterviewType,
  LLMStatus,
  MentorReply,
  MentorSession,
  ModuleContract,
  PersonalizedInsights,
  ProfileData,
  ProfileUpdatePayload,
  ProjectRecommendation,
  QuizAttemptResult,
  QuizAttemptSummary,
  QuizDetail,
  QuizSummary,
  ResumeDocument,
  TopicAssessmentHistoryItem,
  TopicAssessmentResult,
  TopicAssessmentSession,
  WeeklyAssessmentCatalog,
} from "../types/api";

export const dashboardService = {
  getSummary(): Promise<DashboardSummary> {
    return apiRequest<DashboardSummary>("/dashboard");
  },

  createTask(payload: DailyTaskCreatePayload): Promise<DailyTask> {
    return apiRequest<DailyTask>("/tasks", {
      method: "POST",
      body: payload,
    });
  },

  updateTask(
    taskId: number,
    payload: Partial<Pick<DailyTask, "is_completed" | "title" | "priority">>
  ): Promise<DailyTask> {
    return apiRequest<DailyTask>(`/tasks/${taskId}`, {
      method: "PATCH",
      body: payload,
    });
  },

  deleteTask(taskId: number): Promise<void> {
    return apiRequest<void>(`/tasks/${taskId}`, {
      method: "DELETE",
    });
  },
};

export const profileService = {
  getProfile(): Promise<ProfileData> {
    return apiRequest<ProfileData>("/profile");
  },

  updateProfile(payload: ProfileUpdatePayload): Promise<ProfileData> {
    return apiRequest<ProfileData>("/profile", {
      method: "PATCH",
      body: payload,
    });
  },
};

export const modulesService = {
  listContracts(): Promise<ModuleContract[]> {
    return apiRequest<ModuleContract[]>("/modules");
  },

  getContract(slug: string): Promise<ModuleContract> {
    return apiRequest<ModuleContract>(`/modules/${slug}`);
  },
};

export const codingService = {
  listProblems(difficulty?: string, topic?: string): Promise<CodingProblemSummary[]> {
    const params = new URLSearchParams();
    if (difficulty && difficulty !== "all") params.set("difficulty", difficulty);
    if (topic && topic !== "all") params.set("topic", topic);
    const qs = params.toString();
    return apiRequest<CodingProblemSummary[]>(`/coding/problems${qs ? `?${qs}` : ""}`);
  },

  getProblem(slug: string): Promise<CodingProblemDetail> {
    return apiRequest<CodingProblemDetail>(`/coding/problems/${slug}`);
  },

  runCode(
    slug: string,
    payload: { language: CodingLanguage; source_code: string; custom_stdin?: string }
  ): Promise<CodeRunResponse> {
    return apiRequest<CodeRunResponse>(`/coding/problems/${slug}/run`, {
      method: "POST",
      body: payload,
    });
  },

  submitCode(
    slug: string,
    payload: {
      language: CodingLanguage;
      source_code: string;
      time_taken_seconds: number;
    }
  ): Promise<CodingSubmission> {
    return apiRequest<CodingSubmission>(`/coding/problems/${slug}/submit`, {
      method: "POST",
      body: payload,
    });
  },

  listSubmissions(problemSlug?: string): Promise<CodingSubmission[]> {
    const qs = problemSlug ? `?problem_slug=${encodeURIComponent(problemSlug)}` : "";
    return apiRequest<CodingSubmission[]>(`/coding/submissions${qs}`);
  },
};

export const quizService = {
  listQuizzes(category?: string): Promise<QuizSummary[]> {
    const qs = category && category !== "all" ? `?category=${encodeURIComponent(category)}` : "";
    return apiRequest<QuizSummary[]>(`/quizzes${qs}`);
  },

  getQuiz(slug: string): Promise<QuizDetail> {
    return apiRequest<QuizDetail>(`/quizzes/${slug}`);
  },

  submitQuiz(
    slug: string,
    payload: {
      answers: { question_id: number; selected_option_index: number | null }[];
      time_taken_seconds: number;
      timed_out: boolean;
    }
  ): Promise<QuizAttemptResult> {
    return apiRequest<QuizAttemptResult>(`/quizzes/${slug}/submit`, {
      method: "POST",
      body: payload,
    });
  },

  listHistory(): Promise<QuizAttemptSummary[]> {
    return apiRequest<QuizAttemptSummary[]>("/quizzes/history/all");
  },

  getAttemptDetail(attemptId: number): Promise<QuizAttemptResult> {
    return apiRequest<QuizAttemptResult>(`/quizzes/attempts/${attemptId}`);
  },
};

export const gamificationService = {
  getOverview(challengeType?: string): Promise<GamificationOverview> {
    const qs =
      challengeType && challengeType !== "all"
        ? `?challenge_type=${encodeURIComponent(challengeType)}`
        : "";
    return apiRequest<GamificationOverview>(`/gamification/overview${qs}`);
  },

  submitChallenge(
    slug: string,
    payload: {
      selected_option_index?: number | null;
      source_code?: string;
      time_taken_seconds: number;
    }
  ): Promise<ChallengeSubmitResult> {
    return apiRequest<ChallengeSubmitResult>(`/gamification/challenges/${slug}/submit`, {
      method: "POST",
      body: payload,
    });
  },

  startQuickGame(gameType: "aptitude_speed" | "weak_topic"): Promise<TopicAssessmentSession> {
    return apiRequest<TopicAssessmentSession>("/gamification/daily-games/quick-test/start", {
      method: "POST",
      body: { game_type: gameType },
    });
  },
};

export const personalizedService = {
  getInsights(): Promise<PersonalizedInsights> {
    return apiRequest<PersonalizedInsights>("/personalized/insights");
  },

  generatePlan(): Promise<DailyTask[]> {
    return apiRequest<DailyTask[]>("/personalized/generate-plan", {
      method: "POST",
    });
  },

  getFullAnalytics(): Promise<FullAnalytics> {
    return apiRequest<FullAnalytics>("/personalized/full-analytics");
  },
};

export const mentorService = {
  getStatus(): Promise<LLMStatus> {
    return apiRequest<LLMStatus>("/mentor/status");
  },

  listSessions(): Promise<MentorSession[]> {
    return apiRequest<MentorSession[]>("/mentor/sessions");
  },

  createSession(title = "Career Mentor Session"): Promise<MentorSession> {
    return apiRequest<MentorSession>("/mentor/sessions", {
      method: "POST",
      body: { title },
    });
  },

  getSession(sessionId: number): Promise<MentorSession> {
    return apiRequest<MentorSession>(`/mentor/sessions/${sessionId}`);
  },

  deleteSession(sessionId: number): Promise<void> {
    return apiRequest<void>(`/mentor/sessions/${sessionId}`, {
      method: "DELETE",
    });
  },

  sendMessage(sessionId: number, content: string): Promise<MentorReply> {
    return apiRequest<MentorReply>(`/mentor/sessions/${sessionId}/messages`, {
      method: "POST",
      body: { content },
    });
  },
};

export const aiSkillsService = {
  getLatestRoadmap(): Promise<AISkillRoadmap | null> {
    return apiRequest<AISkillRoadmap | null>("/skills/ai-roadmap/latest");
  },

  generateRoadmap(): Promise<AISkillRoadmap> {
    return apiRequest<AISkillRoadmap>("/skills/ai-roadmap/generate", {
      method: "POST",
    });
  },
};

export const interviewService = {
  listSessions(): Promise<InterviewSession[]> {
    return apiRequest<InterviewSession[]>("/interviews");
  },

  getSession(sessionId: number): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/interviews/${sessionId}`);
  },

  startInterview(payload: {
    interview_type: InterviewType;
    difficulty: InterviewDifficulty;
    target_role?: string;
    total_questions: number;
  }): Promise<InterviewSession> {
    return apiRequest<InterviewSession>("/interviews", {
      method: "POST",
      body: payload,
    });
  },

  submitAnswer(sessionId: number, answer: string): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/interviews/${sessionId}/answer`, {
      method: "POST",
      body: { answer },
    });
  },
};

export const projectService = {
  listRecommendations(): Promise<ProjectRecommendation[]> {
    return apiRequest<ProjectRecommendation[]>("/projects");
  },

  recommendProjects(payload: {
    skills: string;
    interests: string;
    experience_level: "beginner" | "intermediate" | "advanced";
    career_goal?: string;
  }): Promise<ProjectRecommendation[]> {
    return apiRequest<ProjectRecommendation[]>("/projects/recommend", {
      method: "POST",
      body: payload,
    });
  },
};

export const resumeService = {
  getResume(): Promise<ResumeDocument> {
    return apiRequest<ResumeDocument>("/resume");
  },

  saveResume(
    payload: Omit<ResumeDocument, "id" | "updated_at">
  ): Promise<ResumeDocument> {
    return apiRequest<ResumeDocument>("/resume", {
      method: "PUT",
      body: payload,
    });
  },

  generateSummary(payload: {
    target_role?: string;
    skills: string[];
    highlights?: string;
  }): Promise<{ summary: string; model_used: string }> {
    return apiRequest<{ summary: string; model_used: string }>(
      "/resume/generate-summary",
      { method: "POST", body: payload }
    );
  },

  downloadPdf(): Promise<Blob> {
    return apiDownloadBlob("/resume/export-pdf");
  },
};

export const atsService = {
  listHistory(): Promise<ATSAnalysisReport[]> {
    return apiRequest<ATSAnalysisReport[]>("/ats/history");
  },

  analyzeResume(
    file: File,
    jobDescription: string,
    targetRole: string
  ): Promise<ATSAnalysisReport> {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("job_description", jobDescription);
    fd.append("target_role", targetRole);
    return apiUpload<ATSAnalysisReport>("/ats/analyze", fd);
  },
};

export const adminService = {
  getAnalytics(): Promise<AdminPlatformAnalytics> {
    return apiRequest<AdminPlatformAnalytics>("/admin/analytics");
  },

  listStudents(): Promise<AdminStudentItem[]> {
    return apiRequest<AdminStudentItem[]>("/admin/students");
  },

  updateStudent(
    userId: number,
    payload: { is_active?: boolean; role?: "student" | "admin" }
  ): Promise<AdminStudentItem> {
    return apiRequest<AdminStudentItem>(`/admin/students/${userId}`, {
      method: "PATCH",
      body: payload,
    });
  },

  listQuestions(): Promise<AdminQuestionItem[]> {
    return apiRequest<AdminQuestionItem[]>("/admin/questions");
  },

  createQuestion(payload: {
    slug: string;
    title: string;
    difficulty: "beginner" | "intermediate" | "advanced";
    topic: string;
    description: string;
    xp_reward: number;
    sample_input: string;
    sample_expected: string;
  }): Promise<AdminQuestionItem> {
    return apiRequest<AdminQuestionItem>("/admin/questions", {
      method: "POST",
      body: payload,
    });
  },

  deleteQuestion(id: number): Promise<void> {
    return apiRequest<void>(`/admin/questions/${id}`, { method: "DELETE" });
  },

  listQuizzes(): Promise<AdminQuizItem[]> {
    return apiRequest<AdminQuizItem[]>("/admin/quizzes");
  },

  createQuiz(payload: {
    slug: string;
    title: string;
    category: "programming" | "aptitude" | "technical";
    topic: string;
    difficulty: "beginner" | "intermediate" | "advanced";
    duration_minutes: number;
    description: string;
    xp_reward: number;
    questions: {
      prompt: string;
      options: string[];
      correct_option_index: number;
      explanation: string;
      topic: string;
    }[];
  }): Promise<AdminQuizItem> {
    return apiRequest<AdminQuizItem>("/admin/quizzes", {
      method: "POST",
      body: payload,
    });
  },

  deleteQuiz(id: number): Promise<void> {
    return apiRequest<void>(`/admin/quizzes/${id}`, { method: "DELETE" });
  },

  listContent(): Promise<AdminContentItem[]> {
    return apiRequest<AdminContentItem[]>("/admin/content");
  },

  createContent(payload: {
    slug: string;
    title: string;
    challenge_type: "daily_coding" | "debugging" | "find_output" | "identify_error";
    language: "python" | "java" | "c" | "cpp";
    difficulty: "beginner" | "intermediate" | "advanced";
    topic: string;
    prompt: string;
    code_snippet: string;
    options: string[];
    correct_option_index: number | null;
    explanation: string;
    xp_reward: number;
  }): Promise<AdminContentItem> {
    return apiRequest<AdminContentItem>("/admin/content", {
      method: "POST",
      body: payload,
    });
  },

  deleteContent(id: number): Promise<void> {
    return apiRequest<void>(`/admin/content/${id}`, { method: "DELETE" });
  },
};

export const assessmentService = {
  getCatalog(): Promise<AssessmentCatalogResponse> {
    return apiRequest<AssessmentCatalogResponse>("/assessments/catalog");
  },

  startAssessment(payload: {
    category: "Java" | "DSA" | "Aptitude";
    topic: string;
    difficulty: "all" | "beginner" | "intermediate" | "advanced";
    question_count: number;
    duration_minutes: number;
  }): Promise<TopicAssessmentSession> {
    return apiRequest<TopicAssessmentSession>("/assessments/start", {
      method: "POST",
      body: payload,
    });
  },

  saveProgress(
    attemptId: number,
    payload: {
      item_id: number;
      selected_option_index?: number | null;
      marked_for_review?: boolean;
    }
  ): Promise<void> {
    return apiRequest<void>(`/assessments/${attemptId}/progress`, {
      method: "PATCH",
      body: payload,
    });
  },

  submitAssessment(
    attemptId: number,
    payload: {
      answers: {
        item_id: number;
        selected_option_index: number | null;
        marked_for_review: boolean;
      }[];
      time_taken_seconds: number;
      timed_out: boolean;
    }
  ): Promise<TopicAssessmentResult> {
    return apiRequest<TopicAssessmentResult>(`/assessments/${attemptId}/submit`, {
      method: "POST",
      body: payload,
    });
  },

  listHistory(): Promise<TopicAssessmentHistoryItem[]> {
    return apiRequest<TopicAssessmentHistoryItem[]>("/assessments/history");
  },

  getAttemptDetail(attemptId: number): Promise<TopicAssessmentResult> {
    return apiRequest<TopicAssessmentResult>(`/assessments/${attemptId}`);
  },

  getWeeklyCatalog(): Promise<WeeklyAssessmentCatalog> {
    return apiRequest<WeeklyAssessmentCatalog>("/assessments/weekly");
  },

  startWeeklyTest(
    category: "Java" | "DSA" | "Aptitude",
    questionCount: number
  ): Promise<TopicAssessmentSession> {
    return apiRequest<TopicAssessmentSession>("/assessments/weekly/start", {
      method: "POST",
      body: { category, question_count: questionCount },
    });
  },
};
