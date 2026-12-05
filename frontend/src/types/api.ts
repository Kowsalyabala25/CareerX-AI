export interface UserPublic {
  id: number;
  email: string;
  full_name: string;
  role: "student" | "admin";
  is_demo?: boolean;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  college: string;
  branch: string;
  graduation_year: number;
  target_role: string;
}

export interface ForgotPasswordResponse {
  message: string;
  delivery_mode: "smtp" | "dev_preview" | "none";
  expires_in_minutes: number;
  dev_reset_link: string | null;
}

export interface ResetPasswordValidateResponse {
  valid: boolean;
  email_hint: string | null;
  message: string;
}

export interface ResetPasswordConfirmResponse {
  message: string;
}

export interface ReadinessBreakdown {
  overall_score: number;
  coding_score: number;
  aptitude_score: number;
  interview_score: number;
  resume_score: number;
  streak_days: number;
  target_role: string;
  readiness_band: string;
}

export interface CodingPerformanceSummary {
  score: number;
  easy_solved: number;
  medium_solved: number;
  hard_solved: number;
  total_solved: number;
  attempted_count: number;
  failed_count: number;
  total_submissions: number;
  total_problems_available: number;
  preferred_language: string;
}

export interface XPTransactionItem {
  id: number;
  source_type: string;
  description: string;
  amount: number;
  created_at: string;
}

export interface XPRuleItem {
  activity: string;
  xp: string;
  rule: string;
}

export interface LevelTierItem {
  level: number;
  name: string;
  min_xp: number;
  max_xp: number | null;
}

export interface LevelInfo {
  level_number: number;
  level_name: string;
  current_xp: number;
  next_level_name: string | null;
  xp_for_current_level: number;
  xp_for_next_level: number | null;
  xp_to_next_level: number;
  progress_percent: number;
}

export interface XPSummary extends LevelInfo {
  xp_points: number;
  recent_history: XPTransactionItem[];
  how_to_earn: XPRuleItem[];
  levels: LevelTierItem[];
}

export interface WeeklyCalendarDay {
  date: string;
  day_label: string;
  completed: boolean;
  activities_count: number;
  xp_earned: number;
  is_today: boolean;
}

export interface StreakSummary {
  current_streak: number;
  longest_streak: number;
  streak_active_today: boolean;
  weekly_calendar: WeeklyCalendarDay[];
}

export interface DailyGameCard {
  game_type: string;
  title: string;
  subtitle: string;
  description: string;
  xp_reward: number;
  completed_today: boolean;
  challenge_slug: string | null;
  target_topic: string;
  route_path: string;
}

export interface WeeklyTestCard {
  category: "Java" | "DSA" | "Aptitude";
  title: string;
  question_count: number;
  duration_minutes: number;
  xp_reward: number;
  description: string;
  completed: boolean;
  attempts_count: number;
  best_score: number | null;
  latest_score: number | null;
  latest_attempt_id: number | null;
  xp_already_claimed: boolean;
}

export interface WeeklyTestProgress {
  week_key: string;
  week_label: string;
  completed_count: number;
  total_count: number;
  tests: WeeklyTestCard[];
}

export interface TopicStrengthItem {
  topic: string;
  domain: string;
  accuracy_percent: number;
  attempts_count: number;
  route_path: string;
}

export interface AptitudePerformanceSummary {
  score: number;
  accuracy: number;
  tests_taken: number;
  quant_percent: number;
  logical_percent: number;
  verbal_percent: number;
}

export type TaskCategory = "coding" | "aptitude" | "resume" | "interview" | "learning";
export type TaskPriority = "high" | "medium" | "low";

export interface DailyTask {
  id: number;
  title: string;
  category: TaskCategory;
  priority: TaskPriority;
  estimated_minutes: number;
  is_completed: boolean;
  route_path: string;
  created_at: string;
}

export interface DailyTaskCreatePayload {
  title: string;
  category: TaskCategory;
  priority: TaskPriority;
  estimated_minutes: number;
  route_path: string;
}

export interface LearningModule {
  id: number;
  title: string;
  domain: string;
  completed_units: number;
  total_units: number;
  progress_percent: number;
  route_path: string;
  status: string;
}

export interface WeakTopic {
  id: number;
  topic: string;
  domain: string;
  mastery_percent: number;
  accuracy_percent: number;
  impact_level: "critical" | "moderate" | "watch";
  recommended_action: string;
  route_path: string;
}

export interface RecommendedActivity {
  id: number;
  title: string;
  description: string;
  category: string;
  estimated_minutes: number;
  xp_reward: number;
  priority_rank: number;
  route_path: string;
}

export interface PerformancePoint {
  id: number;
  label: string;
  coding_score: number;
  aptitude_score: number;
  readiness_score: number;
  problems_solved: number;
}

export interface DashboardSummary {
  student_name: string;
  readiness: ReadinessBreakdown;
  coding_performance: CodingPerformanceSummary;
  aptitude_performance: AptitudePerformanceSummary;
  daily_tasks: DailyTask[];
  learning_progress: LearningModule[];
  weak_topics: WeakTopic[];
  strong_topics: TopicStrengthItem[];
  recommended_activities: RecommendedActivity[];
  performance_trend: PerformancePoint[];
  xp_summary: XPSummary;
  streak_summary: StreakSummary;
  todays_challenges: DailyGameCard[];
  weekly_tests: WeeklyTestProgress;
  badges: BadgeItem[];
}

export interface ProfileData {
  email: string;
  full_name: string;
  college: string;
  degree: string;
  branch: string;
  graduation_year: number;
  target_role: string;
  target_companies: string;
  preferred_language: string;
  daily_study_goal_minutes: number;
  theme_preference: "light" | "dark" | "system";
  streak_days: number;
  overall_readiness_score: number;
}

export type ProfileUpdatePayload = Partial<
  Omit<ProfileData, "email" | "streak_days" | "overall_readiness_score">
>;

export interface ModuleContract {
  slug: string;
  route_path: string;
  title: string;
  stage: string;
  status: string;
  summary: string;
  planned_endpoints: string[];
  data_dependencies: string[];
  capabilities: string[];
}

export type CodingLanguage = "python" | "java" | "c" | "cpp";

export interface VisibleTestCase {
  input: string;
  expected: string;
}

export interface CodingProblemSummary {
  id: number;
  slug: string;
  title: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  topic: string;
  subtopic: string;
  xp_reward: number;
  solved: boolean;
  best_accuracy: number | null;
  attempts_count: number;
}

export interface CodingProblemDetail {
  id: number;
  slug: string;
  title: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  topic: string;
  subtopic: string;
  description: string;
  input_format: string;
  output_format: string;
  constraints: string;
  hints: string[];
  explanation: string;
  time_complexity: string;
  space_complexity: string;
  starter_code: Record<CodingLanguage, string>;
  sample_test_cases: VisibleTestCase[];
  total_test_cases: number;
  xp_reward: number;
  solved: boolean;
}

export interface TestCaseResult {
  case_number: number;
  is_hidden: boolean;
  passed: boolean;
  status: string;
  runtime_ms: number;
  input: string | null;
  expected_output: string | null;
  actual_output: string | null;
  error: string;
}

export interface CodeRunResponse {
  status: string;
  engine: string;
  runtime_ms: number;
  stdout: string;
  stderr: string;
  compile_output: string;
  results: TestCaseResult[];
}

export interface CodingSubmission {
  id: number;
  problem_id: number;
  problem_slug: string;
  problem_title: string;
  language: CodingLanguage;
  status: string;
  passed_tests: number;
  total_tests: number;
  accuracy_percent: number;
  runtime_ms: number;
  time_taken_seconds: number;
  error_message: string;
  is_accepted: boolean;
  execution_engine: string;
  created_at: string;
  test_results: TestCaseResult[];
  source_code: string;
  newly_unlocked_badges: string[];
}

export interface QuizSummary {
  id: number;
  slug: string;
  title: string;
  category: "programming" | "aptitude" | "technical";
  topic: string;
  difficulty: string;
  duration_minutes: number;
  description: string;
  xp_reward: number;
  question_count: number;
  attempts_count: number;
  best_score: number | null;
}

export interface QuizQuestionPublic {
  id: number;
  prompt: string;
  code_snippet: string;
  options: string[];
  topic: string;
}

export interface QuizDetail {
  id: number;
  slug: string;
  title: string;
  category: "programming" | "aptitude" | "technical";
  topic: string;
  difficulty: string;
  duration_minutes: number;
  description: string;
  xp_reward: number;
  questions: QuizQuestionPublic[];
}

export interface QuizQuestionReview {
  question_id: number;
  prompt: string;
  code_snippet: string;
  options: string[];
  selected_option_index: number | null;
  correct_option_index: number;
  is_correct: boolean;
  explanation: string;
  topic: string;
}

export interface QuizAttemptResult {
  id: number;
  quiz_slug: string;
  quiz_title: string;
  category: string;
  score_percent: number;
  correct_count: number;
  total_questions: number;
  time_taken_seconds: number;
  timed_out: boolean;
  xp_earned: number;
  created_at: string;
  newly_unlocked_badges: string[];
  review: QuizQuestionReview[];
}

export interface QuizAttemptSummary {
  id: number;
  quiz_slug: string;
  quiz_title: string;
  category: string;
  score_percent: number;
  correct_count: number;
  total_questions: number;
  time_taken_seconds: number;
  timed_out: boolean;
  xp_earned: number;
  created_at: string;
}

export type ChallengeType =
  | "daily_coding"
  | "debugging"
  | "find_output"
  | "identify_error";

export interface GamifiedChallenge {
  id: number;
  slug: string;
  title: string;
  challenge_type: ChallengeType;
  language: CodingLanguage;
  difficulty: string;
  topic: string;
  prompt: string;
  code_snippet: string;
  options: string[];
  xp_reward: number;
  is_daily_featured: boolean;
  completed: boolean;
}

export interface ChallengeSubmitResult {
  challenge_slug: string;
  is_correct: boolean;
  xp_earned: number;
  feedback: string;
  explanation: string;
  test_results: TestCaseResult[];
  newly_unlocked_badges: string[];
  current_xp: number;
  streak_days: number;
}

export interface BadgeItem {
  code: string;
  name: string;
  description: string;
  icon_name: string;
  xp_bonus: number;
  earned: boolean;
  earned_at: string | null;
}

export interface LeaderboardEntry {
  rank: number;
  full_name: string;
  college: string;
  xp_points: number;
  streak_days: number;
  overall_readiness_score: number;
  is_current_user: boolean;
}

export interface GamificationOverview {
  xp_points: number;
  streak_days: number;
  longest_streak: number;
  streak_active_today: boolean;
  challenges_completed: number;
  badges: BadgeItem[];
  leaderboard: LeaderboardEntry[];
  challenges: GamifiedChallenge[];
  weekly_calendar: WeeklyCalendarDay[];
  level_info: LevelInfo | null;
  xp_history: XPTransactionItem[];
  xp_rules: XPRuleItem[];
  daily_games: DailyGameCard[];
}

export interface TopicPerformanceItem {
  topic: string;
  domain: string;
  accuracy_percent: number;
  attempts_count: number;
  status: "strong" | "improving" | "weak";
}

export interface MistakePattern {
  id: number;
  topic: string;
  domain: string;
  mistake_pattern: string;
  occurrence_count: number;
  last_occurred_at: string;
}

export interface RecommendedExercise {
  title: string;
  exercise_type: "coding" | "quiz" | "challenge";
  topic: string;
  difficulty: string;
  reason: string;
  route_path: string;
  slug: string;
}

export interface PerformanceDelta {
  metric: string;
  previous_value: number;
  current_value: number;
  delta: number;
}

export interface PersonalizedInsights {
  coding_accuracy_avg: number;
  coding_avg_time_seconds: number;
  quiz_accuracy_avg: number;
  total_coding_submissions: number;
  total_quiz_attempts: number;
  topic_breakdown: TopicPerformanceItem[];
  repeated_mistakes: MistakePattern[];
  recommended_exercises: RecommendedExercise[];
  performance_comparison: PerformanceDelta[];
}

export interface LLMStatus {
  configured: boolean;
  provider: string;
  model: string;
  message: string;
}

export interface MentorMessage {
  id: number;
  session_id: number;
  role: "user" | "assistant";
  content: string;
  model_used: string;
  created_at: string;
}

export interface MentorSession {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
  messages: MentorMessage[];
}

export interface MentorReply {
  session_id: number;
  user_message: MentorMessage;
  assistant_message: MentorMessage;
}

export interface WeakTopicAnalysisItem {
  topic: string;
  root_cause: string;
  priority: string;
  target_accuracy: string;
}

export interface RoadmapPhaseItem {
  phase: string;
  duration: string;
  focus_topics: string[];
  milestones: string[];
  recommended_practice: string;
}

export interface AISkillRoadmap {
  id: number;
  executive_summary: string;
  weak_topics_analysis: WeakTopicAnalysisItem[];
  improvement_areas: string[];
  roadmap_phases: RoadmapPhaseItem[];
  model_used: string;
  created_at: string;
}

export type InterviewType = "technical" | "hr" | "java" | "python" | "aptitude";
export type InterviewDifficulty = "beginner" | "intermediate" | "advanced";

export interface InterviewTurn {
  id: number;
  turn_number: number;
  question: string;
  focus_topic: string;
  student_answer: string;
  technical_score: number | null;
  communication_score: number | null;
  technical_feedback: string;
  communication_feedback: string;
  ideal_answer_points: string[];
  is_answered: boolean;
}

export interface InterviewFinalReport {
  summary: string;
  strengths: string[];
  improvements: string[];
  next_steps: string[];
}

export interface InterviewSession {
  id: number;
  interview_type: InterviewType;
  difficulty: InterviewDifficulty;
  target_role: string;
  total_questions: number;
  status: "in_progress" | "completed";
  overall_score: number | null;
  technical_score: number | null;
  communication_score: number | null;
  final_report: InterviewFinalReport | null;
  model_used: string;
  created_at: string;
  turns: InterviewTurn[];
}

export interface ProjectRecommendation {
  id: number;
  title: string;
  problem_statement: string;
  technologies: string[];
  features: string[];
  difficulty: string;
  development_roadmap: string[];
  github_repo_name: string;
  github_url: string;
  github_stars: number;
  github_verified: boolean;
  skills_input: string;
  interests_input: string;
  experience_level: string;
  career_goal: string;
  created_at: string;
}

export type ResumeTemplateId = "modern_clean" | "classic_ats" | "executive_minimal";

export interface EducationEntry {
  institution: string;
  degree: string;
  year: string;
  grade: string;
}

export interface ProjectEntry {
  title: string;
  tech_stack: string;
  description: string;
  highlights: string[];
}

export interface InternshipEntry {
  company: string;
  role: string;
  duration: string;
  highlights: string[];
}

export interface ResumeDocument {
  id: number;
  template_id: ResumeTemplateId;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  headline: string;
  summary: string;
  education: EducationEntry[];
  skills: string[];
  projects: ProjectEntry[];
  internships: InternshipEntry[];
  certifications: string[];
  achievements: string[];
  updated_at: string;
}

export interface ATSSectionFeedbackItem {
  section: string;
  status: string;
  feedback: string;
}

export interface ATSAnalysisReport {
  id: number;
  filename: string;
  file_type: string;
  target_role: string;
  estimated_score: number;
  keyword_match_score: number;
  section_completeness_score: number;
  impact_metrics_score: number;
  matched_keywords: string[];
  missing_keywords: string[];
  skill_gaps: string[];
  section_feedback: ATSSectionFeedbackItem[];
  extracted_char_count: number;
  ai_feedback_used: string;
  created_at: string;
}

export interface FullAnalytics {
  placement_readiness: {
    overall_score: number;
    readiness_band: string;
    coding_score: number;
    aptitude_score: number;
    interview_score: number;
    resume_score: number;
  };
  question_stats: {
    total_questions_attempted: number;
    correct_answers: number;
    incorrect_answers: number;
    total_time_spent_seconds: number;
  };
  coding_stats: {
    total_submissions: number;
    accepted_submissions: number;
    unique_solved: number;
    total_problems: number;
    accuracy_avg: number;
    avg_solve_seconds: number;
    easy_solved: number;
    medium_solved: number;
    hard_solved: number;
  };
  quiz_performance: {
    category: string;
    avg_score: number;
    attempts: number;
  }[];
  assessment_scores: {
    title: string;
    score_percent: number;
    correct_count: number;
    question_count: number;
    time_taken_seconds: number;
    created_at: string;
  }[];
  topic_wise_accuracy: {
    topic: string;
    domain: string;
    accuracy_percent: number;
    attempts_count: number;
    status: "strong" | "improving" | "weak";
  }[];
  strongest_topics: {
    topic: string;
    domain: string;
    accuracy_percent: number;
    attempts_count: number;
  }[];
  weakest_topics: {
    topic: string;
    domain: string;
    mastery_percent: number;
    impact_level: string;
  }[];
  learning_progress: {
    title: string;
    domain: string;
    completed_units: number;
    total_units: number;
    progress_percent: number;
  }[];
  interview_scores: {
    id: number;
    interview_type: string;
    overall_score: number;
    technical_score: number;
    communication_score: number;
    created_at: string;
  }[];
  daily_activity: {
    tasks_completed: number;
    tasks_total: number;
    coding_submissions: number;
    quiz_attempts: number;
    challenges_completed: number;
    interviews_completed: number;
    streak_days: number;
    xp_points: number;
  };
  skill_improvement: PerformanceDelta[];
  readiness_trend: {
    label: string;
    coding_score: number;
    aptitude_score: number;
    readiness_score: number;
  }[];
}

export interface TopicCatalogItem {
  category: "Java" | "DSA" | "Aptitude";
  topic: string;
  subtopics: string[];
  total_questions: number;
  beginner_count: number;
  intermediate_count: number;
  advanced_count: number;
  attempts_count: number;
  best_score: number | null;
}

export interface AssessmentCatalogResponse {
  total_questions: number;
  category_counts: Record<string, number>;
  topics: TopicCatalogItem[];
}

export interface AssessmentQuestionPublic {
  item_id: number;
  question_id: number;
  order_index: number;
  topic: string;
  subtopic: string;
  difficulty: string;
  prompt: string;
  code_snippet: string;
  options: string[];
  selected_option_index: number | null;
  marked_for_review: boolean;
}

export interface TopicAssessmentSession {
  id: number;
  category: string;
  topic: string;
  assessment_type?: string;
  week_key?: string;
  difficulty: string;
  duration_minutes: number;
  question_count: number;
  status: string;
  created_at: string;
  questions: AssessmentQuestionPublic[];
}

export interface AssessmentReviewItem {
  item_id: number;
  order_index: number;
  topic: string;
  subtopic: string;
  difficulty: string;
  prompt: string;
  code_snippet: string;
  options: string[];
  selected_option_index: number | null;
  correct_option_index: number;
  is_correct: boolean;
  marked_for_review: boolean;
  explanation: string;
}

export interface TopicAssessmentResult {
  id: number;
  category: string;
  topic: string;
  assessment_type: string;
  week_key: string;
  difficulty: string;
  duration_minutes: number;
  question_count: number;
  score_percent: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  time_taken_seconds: number;
  timed_out: boolean;
  xp_earned: number;
  created_at: string;
  completed_at: string | null;
  newly_unlocked_badges: string[];
  review: AssessmentReviewItem[];
}

export interface TopicAssessmentHistoryItem {
  id: number;
  category: string;
  topic: string;
  assessment_type: string;
  week_key: string;
  difficulty: string;
  question_count: number;
  score_percent: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  time_taken_seconds: number;
  timed_out: boolean;
  xp_earned: number;
  created_at: string;
}

export interface WeeklyAssessmentCatalog {
  week_key: string;
  week_label: string;
  completed_count: number;
  total_count: number;
  tests: WeeklyTestCard[];
}

export interface AdminPlatformAnalytics {
  total_students: number;
  active_students: number;
  total_coding_questions: number;
  total_coding_submissions: number;
  accepted_submissions: number;
  total_quizzes: number;
  total_quiz_attempts: number;
  total_gamified_challenges: number;
  total_mock_interviews: number;
  total_ats_scans: number;
  avg_readiness_score: number;
}

export interface AdminStudentItem {
  id: number;
  full_name: string;
  email: string;
  role: "student" | "admin";
  is_active: boolean;
  college: string;
  target_role: string;
  overall_readiness_score: number;
  xp_points: number;
  streak_days: number;
  created_at: string;
}

export interface AdminQuestionItem {
  id: number;
  slug: string;
  title: string;
  difficulty: string;
  topic: string;
  xp_reward: number;
}

export interface AdminQuizItem {
  id: number;
  slug: string;
  title: string;
  category: string;
  topic: string;
  duration_minutes: number;
  question_count: number;
}

export interface AdminContentItem {
  id: number;
  slug: string;
  title: string;
  challenge_type: string;
  language: string;
  topic: string;
  xp_reward: number;
}
