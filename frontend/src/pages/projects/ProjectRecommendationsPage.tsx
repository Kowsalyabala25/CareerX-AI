import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  ExternalLink,
  FolderGit2,
  GitBranch,
  Layers,
  Sparkles,
  Star,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { LLMStatusBanner } from "../../components/ui/LLMStatusBanner";
import { projectService } from "../../services/careerxService";
import type { ProjectRecommendation } from "../../types/api";

export function ProjectRecommendationsPage() {
  const [projects, setProjects] = useState<ProjectRecommendation[]>([]);
  const [skills, setSkills] = useState("Python, React, FastAPI, PostgreSQL");
  const [interests, setInterests] = useState("AI Systems, Developer Tools, FinTech");
  const [experienceLevel, setExperienceLevel] = useState<
    "beginner" | "intermediate" | "advanced"
  >("intermediate");
  const [careerGoal, setCareerGoal] = useState("");

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadProjects = useCallback(async () => {
    try {
      const list = await projectService.listRecommendations();
      setProjects(list);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recommendations.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  const handleGenerate = async (e: FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      const created = await projectService.recommendProjects({
        skills,
        interests,
        experience_level: experienceLevel,
        career_goal: careerGoal.trim() || undefined,
      });
      setProjects((prev) => [...created, ...prev]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not generate project recommendations. Verify LLM configuration."
      );
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-up">
      <LLMStatusBanner />

      {/* Generator Form */}
      <form onSubmit={handleGenerate} className="cx-card space-y-4 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <Badge tone="brand">AI Project Advisor + Live GitHub Verification</Badge>
            <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
              Personalized Portfolio Project Recommendations
            </h2>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Tailored to your programming skills, interests, experience level, career goal, and verified against GitHub repositories.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Programming Skills
            </label>
            <input
              type="text"
              required
              value={skills}
              onChange={(e) => setSkills(e.target.value)}
              className="cx-input text-xs"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Domain Interests
            </label>
            <input
              type="text"
              required
              value={interests}
              onChange={(e) => setInterests(e.target.value)}
              className="cx-input text-xs"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Experience Level
            </label>
            <select
              value={experienceLevel}
              onChange={(e) =>
                setExperienceLevel(
                  e.target.value as "beginner" | "intermediate" | "advanced"
                )
              }
              className="cx-input text-xs"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Career Goal (Optional)
            </label>
            <input
              type="text"
              placeholder="Defaults to your profile role"
              value={careerGoal}
              onChange={(e) => setCareerGoal(e.target.value)}
              className="cx-input text-xs"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={generating}
            className="cx-btn-primary text-xs"
          >
            <Sparkles className="h-4 w-4" />
            {generating ? "Generating & Verifying GitHub Refs..." : "Generate AI Projects"}
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Project Cards */}
      {loading ? (
        <div className="cx-card h-64 animate-pulse" />
      ) : projects.length === 0 ? (
        <div className="cx-card flex flex-col items-center justify-center p-10 text-center">
          <FolderGit2 className="h-8 w-8 text-brand-500" />
          <h3 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
            No project blueprints generated yet
          </h3>
          <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
            Enter your skills and interests above and click <strong>Generate AI Projects</strong> to create custom roadmaps with verified GitHub references.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {projects.map((proj) => (
            <article key={proj.id} className="cx-card flex flex-col justify-between p-6">
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge tone="brand">{proj.difficulty}</Badge>
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    Goal: {proj.career_goal}
                  </span>
                </div>

                <div>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                    {proj.title}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                    {proj.problem_statement}
                  </p>
                </div>

                {/* Technologies */}
                <div className="flex flex-wrap gap-1.5">
                  {proj.technologies.map((tech) => (
                    <Badge key={tech} tone="cyan">
                      <Layers className="h-3 w-3" />
                      {tech}
                    </Badge>
                  ))}
                </div>

                {/* Core Features */}
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Core Features
                  </p>
                  <ul className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                    {proj.features.map((feat, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                        <span>{feat}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Development Roadmap */}
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Development Roadmap
                  </p>
                  <ol className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                    {proj.development_roadmap.map((step, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded bg-brand-100 font-mono text-[10px] font-bold text-brand-700 dark:bg-brand-500/20 dark:text-brand-300">
                          {i + 1}
                        </span>
                        <span>{step}</span>
                      </li>
                    ))}
                  </ol>
                </div>
              </div>

              {/* Verified GitHub Reference */}
              <div className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
                {proj.github_verified && proj.github_url ? (
                  <a
                    href={proj.github_url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center justify-between gap-3 rounded-xl border border-emerald-200/80 bg-emerald-50/60 px-3.5 py-2.5 text-xs transition-colors hover:bg-emerald-100/70 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:hover:bg-emerald-500/20"
                  >
                    <div className="flex min-w-0 items-center gap-2">
                      <GitBranch className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                      <span className="truncate font-mono font-semibold text-emerald-800 dark:text-emerald-200">
                        {proj.github_repo_name}
                      </span>
                      <Badge tone="emerald">Verified</Badge>
                    </div>
                    <div className="flex shrink-0 items-center gap-2 font-mono text-emerald-700 dark:text-emerald-300">
                      <Star className="h-3.5 w-3.5" />
                      <span>{proj.github_stars.toLocaleString()}</span>
                      <ExternalLink className="h-3.5 w-3.5" />
                    </div>
                  </a>
                ) : (
                  <p className="text-[11px] text-slate-400">
                    No verified external GitHub reference available for this niche.
                  </p>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
