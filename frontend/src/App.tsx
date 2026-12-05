import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { ThemeProvider } from "./contexts/ThemeContext";
import { AdminDashboardPage } from "./pages/admin/AdminDashboardPage";
import { ATSAnalyzerPage } from "./pages/ats/ATSAnalyzerPage";
import { LoginPage } from "./pages/auth/LoginPage";
import { ForgotPasswordPage } from "./pages/auth/ForgotPasswordPage";
import { RegisterPage } from "./pages/auth/RegisterPage";
import { ResetPasswordPage } from "./pages/auth/ResetPasswordPage";
import { GamifiedLearningPage } from "./pages/challenges/GamifiedLearningPage";
import { CodingPracticePage } from "./pages/coding/CodingPracticePage";
import { DashboardPage } from "./pages/dashboard/DashboardPage";
import { MockInterviewPage } from "./pages/interviews/MockInterviewPage";
import { MentorChatPage } from "./pages/mentor/MentorChatPage";
import { PerformanceAnalyticsPage } from "./pages/personalized/PerformanceAnalyticsPage";
import { SkillAnalysisPage } from "./pages/personalized/SkillAnalysisPage";
import { ProjectRecommendationsPage } from "./pages/projects/ProjectRecommendationsPage";
import { QuizzesPage } from "./pages/quizzes/QuizzesPage";
import { ResumeBuilderPage } from "./pages/resume/ResumeBuilderPage";
import { ProfileSettingsPage } from "./pages/settings/ProfileSettingsPage";

function ProtectedRoute({ children }: { children: JSX.Element }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-canvasLight dark:bg-surface-canvasDark">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand-500 border-t-transparent" />
      </div>
    );
  }

  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

function PublicOnlyRoute({ children }: { children: JSX.Element }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return null;
  return isAuthenticated ? <Navigate to="/dashboard" replace /> : children;
}

function AdminRoute({ children }: { children: JSX.Element }) {
  const { user, isLoading } = useAuth();
  if (isLoading) return null;
  return user?.role === "admin" ? children : <Navigate to="/dashboard" replace />;
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <Routes>
          <Route
            path="/login"
            element={
              <PublicOnlyRoute>
                <LoginPage />
              </PublicOnlyRoute>
            }
          />
          <Route
            path="/register"
            element={
              <PublicOnlyRoute>
                <RegisterPage />
              </PublicOnlyRoute>
            }
          />
          <Route
            path="/forgot-password"
            element={
              <PublicOnlyRoute>
                <ForgotPasswordPage />
              </PublicOnlyRoute>
            }
          />
          <Route
            path="/reset-password"
            element={
              <PublicOnlyRoute>
                <ResetPasswordPage />
              </PublicOnlyRoute>
            }
          />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="mentor" element={<MentorChatPage />} />
            <Route path="coding" element={<CodingPracticePage />} />
            <Route path="challenges" element={<GamifiedLearningPage />} />
            <Route path="quizzes" element={<QuizzesPage />} />
            <Route path="skills" element={<SkillAnalysisPage />} />
            <Route path="interviews" element={<MockInterviewPage />} />
            <Route path="projects" element={<ProjectRecommendationsPage />} />
            <Route path="resume" element={<ResumeBuilderPage />} />
            <Route path="ats" element={<ATSAnalyzerPage />} />
            <Route path="analytics" element={<PerformanceAnalyticsPage />} />
            <Route path="settings" element={<ProfileSettingsPage />} />
            <Route
              path="admin"
              element={
                <AdminRoute>
                  <AdminDashboardPage />
                </AdminRoute>
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
