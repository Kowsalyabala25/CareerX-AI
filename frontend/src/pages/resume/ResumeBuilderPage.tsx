import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileText,
  Plus,
  Save,
  Sparkles,
  Trash2,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { LLMStatusBanner } from "../../components/ui/LLMStatusBanner";
import { resumeService } from "../../services/careerxService";
import type { ResumeDocument, ResumeTemplateId } from "../../types/api";

const TEMPLATES: { id: ResumeTemplateId; name: string; desc: string }[] = [
  { id: "modern_clean", name: "Modern Clean", desc: "Indigo accents & structured hierarchy" },
  { id: "classic_ats", name: "Classic ATS", desc: "Centered header, strict monochrome" },
  { id: "executive_minimal", name: "Executive Minimal", desc: "Sky-blue section rules, crisp density" },
];

export function ResumeBuilderPage() {
  const [resume, setResume] = useState<ResumeDocument | null>(null);
  const [skillsText, setSkillsText] = useState("");
  const [certsText, setCertsText] = useState("");
  const [achievementsText, setAchievementsText] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [generatingSummary, setGeneratingSummary] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    resumeService
      .getResume()
      .then((doc) => {
        if (!active) return;
        setResume(doc);
        setSkillsText(doc.skills.join(", "));
        setCertsText(doc.certifications.join("\n"));
        setAchievementsText(doc.achievements.join("\n"));
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Unable to load resume.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const buildPayload = (doc: ResumeDocument) => ({
    template_id: doc.template_id,
    full_name: doc.full_name,
    email: doc.email,
    phone: doc.phone,
    location: doc.location,
    linkedin_url: doc.linkedin_url,
    github_url: doc.github_url,
    portfolio_url: doc.portfolio_url,
    headline: doc.headline,
    summary: doc.summary,
    education: doc.education,
    skills: skillsText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean),
    projects: doc.projects,
    internships: doc.internships,
    certifications: certsText
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean),
    achievements: achievementsText
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean),
  });

  const handleSave = async () => {
    if (!resume) return;
    setSaving(true);
    setBanner(null);
    setError(null);
    try {
      const saved = await resumeService.saveResume(buildPayload(resume));
      setResume(saved);
      setBanner("Resume saved to database.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save resume.");
    } finally {
      setSaving(false);
    }
  };

  const handleGenerateSummary = async () => {
    if (!resume) return;
    setGeneratingSummary(true);
    setError(null);
    try {
      const parsedSkills = skillsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const highlights = [
        ...resume.projects.map((p) => `${p.title}: ${p.description}`),
        ...resume.internships.map((i) => `${i.role} at ${i.company}`),
      ]
        .filter(Boolean)
        .join("; ");

      const res = await resumeService.generateSummary({
        target_role: resume.headline,
        skills: parsedSkills,
        highlights,
      });
      setResume({ ...resume, summary: res.summary });
      setBanner(`AI Summary generated (${res.model_used}). Remember to Save.`);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not generate AI summary. Verify LLM configuration."
      );
    } finally {
      setGeneratingSummary(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!resume) return;
    setDownloading(true);
    setError(null);
    try {
      const saved = await resumeService.saveResume(buildPayload(resume));
      setResume(saved);
      const blob = await resumeService.downloadPdf();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(resume.full_name || "CareerX_Resume").replace(/\s+/g, "_")}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "PDF export failed.");
    } finally {
      setDownloading(false);
    }
  };

  if (loading || !resume) {
    return <div className="cx-card h-96 animate-pulse p-6" />;
  }

  const parsedSkills = skillsText
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  return (
    <div className="space-y-5 animate-fade-up">
      <LLMStatusBanner />

      {/* Top Action Bar */}
      <div className="cx-card flex flex-wrap items-center justify-between gap-3 p-4">
        <div className="flex items-center gap-2.5">
          <FileText className="h-5 w-5 text-brand-500" />
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              AI Resume Builder &amp; PDF Studio
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Select a template, customize sections, generate an AI summary, and export PDF.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={saving}
            onClick={() => void handleSave()}
            className="cx-btn-secondary text-xs"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Draft"}
          </button>

          <button
            type="button"
            disabled={downloading}
            onClick={() => void handleDownloadPdf()}
            className="cx-btn-primary text-xs"
          >
            <Download className="h-4 w-4" />
            {downloading ? "Building PDF..." : "Download PDF"}
          </button>
        </div>
      </div>

      {banner && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4" />
          {banner}
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Left Editor */}
        <div className="space-y-5 xl:col-span-6">
          {/* Template Picker */}
          <section className="cx-card p-5">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              1. Resume Template
            </h3>
            <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              {TEMPLATES.map((tpl) => (
                <button
                  key={tpl.id}
                  type="button"
                  onClick={() => setResume({ ...resume, template_id: tpl.id })}
                  className={`rounded-xl border p-3 text-left text-xs transition-all ${
                    resume.template_id === tpl.id
                      ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/15"
                      : "border-slate-200 hover:border-brand-300 dark:border-slate-800"
                  }`}
                >
                  <p className="font-bold text-slate-900 dark:text-white">{tpl.name}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">{tpl.desc}</p>
                </button>
              ))}
            </div>
          </section>

          {/* Student Contact Details */}
          <section className="cx-card space-y-3 p-5">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              2. Student Details
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <input
                placeholder="Full Name"
                value={resume.full_name}
                onChange={(e) => setResume({ ...resume, full_name: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="Target Role Headline"
                value={resume.headline}
                onChange={(e) => setResume({ ...resume, headline: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="Email"
                value={resume.email}
                onChange={(e) => setResume({ ...resume, email: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="Phone"
                value={resume.phone}
                onChange={(e) => setResume({ ...resume, phone: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="Location (e.g. Bengaluru, IN)"
                value={resume.location}
                onChange={(e) => setResume({ ...resume, location: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="LinkedIn URL"
                value={resume.linkedin_url}
                onChange={(e) => setResume({ ...resume, linkedin_url: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="GitHub URL"
                value={resume.github_url}
                onChange={(e) => setResume({ ...resume, github_url: e.target.value })}
                className="cx-input text-xs"
              />
              <input
                placeholder="Portfolio URL"
                value={resume.portfolio_url}
                onChange={(e) => setResume({ ...resume, portfolio_url: e.target.value })}
                className="cx-input text-xs"
              />
            </div>
          </section>

          {/* Professional Summary */}
          <section className="cx-card space-y-3 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                3. Professional Summary
              </h3>
              <button
                type="button"
                disabled={generatingSummary}
                onClick={() => void handleGenerateSummary()}
                className="cx-btn-secondary px-3 py-1.5 text-xs"
              >
                <Sparkles className="h-3.5 w-3.5 text-brand-500" />
                {generatingSummary ? "Generating..." : "AI Generate Summary"}
              </button>
            </div>
            <textarea
              rows={3}
              placeholder="Write or AI-generate a concise 2-3 sentence summary..."
              value={resume.summary}
              onChange={(e) => setResume({ ...resume, summary: e.target.value })}
              className="cx-input text-xs"
            />
          </section>

          {/* Education & Skills */}
          <section className="cx-card space-y-4 p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                4. Education &amp; Technical Skills
              </h3>
              <button
                type="button"
                onClick={() =>
                  setResume({
                    ...resume,
                    education: [
                      ...resume.education,
                      { institution: "", degree: "", year: "", grade: "" },
                    ],
                  })
                }
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 dark:text-brand-400"
              >
                <Plus className="h-3.5 w-3.5" /> Add Education
              </button>
            </div>

            {resume.education.map((edu, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200/80 p-3 sm:grid-cols-2 dark:border-slate-800"
              >
                <input
                  placeholder="Institution"
                  value={edu.institution}
                  onChange={(e) => {
                    const next = [...resume.education];
                    next[idx] = { ...edu, institution: e.target.value };
                    setResume({ ...resume, education: next });
                  }}
                  className="cx-input text-xs"
                />
                <input
                  placeholder="Degree & Branch"
                  value={edu.degree}
                  onChange={(e) => {
                    const next = [...resume.education];
                    next[idx] = { ...edu, degree: e.target.value };
                    setResume({ ...resume, education: next });
                  }}
                  className="cx-input text-xs"
                />
                <input
                  placeholder="Graduation Year"
                  value={edu.year}
                  onChange={(e) => {
                    const next = [...resume.education];
                    next[idx] = { ...edu, year: e.target.value };
                    setResume({ ...resume, education: next });
                  }}
                  className="cx-input text-xs"
                />
                <div className="flex gap-2">
                  <input
                    placeholder="CGPA / %"
                    value={edu.grade}
                    onChange={(e) => {
                      const next = [...resume.education];
                      next[idx] = { ...edu, grade: e.target.value };
                      setResume({ ...resume, education: next });
                    }}
                    className="cx-input flex-1 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() =>
                      setResume({
                        ...resume,
                        education: resume.education.filter((_, i) => i !== idx),
                      })
                    }
                    className="rounded-lg p-2 text-slate-400 hover:text-rose-500"
                    aria-label="Remove education"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                Skills (comma-separated)
              </label>
              <input
                value={skillsText}
                onChange={(e) => setSkillsText(e.target.value)}
                placeholder="Python, Java, React, FastAPI, PostgreSQL, Docker"
                className="cx-input text-xs"
              />
            </div>
          </section>

          {/* Projects & Internships */}
          <section className="cx-card space-y-4 p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                5. Projects &amp; Internships
              </h3>
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() =>
                    setResume({
                      ...resume,
                      projects: [
                        ...resume.projects,
                        { title: "", tech_stack: "", description: "", highlights: [] },
                      ],
                    })
                  }
                  className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 dark:text-brand-400"
                >
                  <Plus className="h-3.5 w-3.5" /> Project
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setResume({
                      ...resume,
                      internships: [
                        ...resume.internships,
                        { company: "", role: "", duration: "", highlights: [] },
                      ],
                    })
                  }
                  className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 dark:text-sky-400"
                >
                  <Plus className="h-3.5 w-3.5" /> Internship
                </button>
              </div>
            </div>

            {resume.internships.map((exp, idx) => (
              <div
                key={`int-${idx}`}
                className="space-y-2 rounded-xl border border-slate-200/80 p-3 dark:border-slate-800"
              >
                <div className="flex items-center justify-between">
                  <Badge tone="cyan">Internship #{idx + 1}</Badge>
                  <button
                    type="button"
                    onClick={() =>
                      setResume({
                        ...resume,
                        internships: resume.internships.filter((_, i) => i !== idx),
                      })
                    }
                    className="text-slate-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                  <input
                    placeholder="Company"
                    value={exp.company}
                    onChange={(e) => {
                      const next = [...resume.internships];
                      next[idx] = { ...exp, company: e.target.value };
                      setResume({ ...resume, internships: next });
                    }}
                    className="cx-input text-xs"
                  />
                  <input
                    placeholder="Role"
                    value={exp.role}
                    onChange={(e) => {
                      const next = [...resume.internships];
                      next[idx] = { ...exp, role: e.target.value };
                      setResume({ ...resume, internships: next });
                    }}
                    className="cx-input text-xs"
                  />
                  <input
                    placeholder="Duration"
                    value={exp.duration}
                    onChange={(e) => {
                      const next = [...resume.internships];
                      next[idx] = { ...exp, duration: e.target.value };
                      setResume({ ...resume, internships: next });
                    }}
                    className="cx-input text-xs"
                  />
                </div>
                <textarea
                  rows={2}
                  placeholder="Impact bullet points (one per line)"
                  value={exp.highlights.join("\n")}
                  onChange={(e) => {
                    const next = [...resume.internships];
                    next[idx] = { ...exp, highlights: e.target.value.split("\n") };
                    setResume({ ...resume, internships: next });
                  }}
                  className="cx-input text-xs"
                />
              </div>
            ))}

            {resume.projects.map((proj, idx) => (
              <div
                key={`proj-${idx}`}
                className="space-y-2 rounded-xl border border-slate-200/80 p-3 dark:border-slate-800"
              >
                <div className="flex items-center justify-between">
                  <Badge tone="brand">Project #{idx + 1}</Badge>
                  <button
                    type="button"
                    onClick={() =>
                      setResume({
                        ...resume,
                        projects: resume.projects.filter((_, i) => i !== idx),
                      })
                    }
                    className="text-slate-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <input
                    placeholder="Project Title"
                    value={proj.title}
                    onChange={(e) => {
                      const next = [...resume.projects];
                      next[idx] = { ...proj, title: e.target.value };
                      setResume({ ...resume, projects: next });
                    }}
                    className="cx-input text-xs"
                  />
                  <input
                    placeholder="Tech Stack"
                    value={proj.tech_stack}
                    onChange={(e) => {
                      const next = [...resume.projects];
                      next[idx] = { ...proj, tech_stack: e.target.value };
                      setResume({ ...resume, projects: next });
                    }}
                    className="cx-input text-xs"
                  />
                </div>
                <input
                  placeholder="One-line project summary"
                  value={proj.description}
                  onChange={(e) => {
                    const next = [...resume.projects];
                    next[idx] = { ...proj, description: e.target.value };
                    setResume({ ...resume, projects: next });
                  }}
                  className="cx-input text-xs"
                />
                <textarea
                  rows={2}
                  placeholder="Key highlights (one per line)"
                  value={proj.highlights.join("\n")}
                  onChange={(e) => {
                    const next = [...resume.projects];
                    next[idx] = { ...proj, highlights: e.target.value.split("\n") };
                    setResume({ ...resume, projects: next });
                  }}
                  className="cx-input text-xs"
                />
              </div>
            ))}
          </section>

          {/* Certifications & Achievements */}
          <section className="cx-card grid grid-cols-1 gap-4 p-5 sm:grid-cols-2">
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-900 dark:text-white">
                6. Certifications (1 per line)
              </h3>
              <textarea
                rows={3}
                value={certsText}
                onChange={(e) => setCertsText(e.target.value)}
                placeholder="AWS Cloud Practitioner&#10;Oracle Java SE 17"
                className="cx-input text-xs"
              />
            </div>
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-900 dark:text-white">
                7. Achievements (1 per line)
              </h3>
              <textarea
                rows={3}
                value={achievementsText}
                onChange={(e) => setAchievementsText(e.target.value)}
                placeholder="Finalist, Smart India Hackathon&#10;300+ DSA problems solved"
                className="cx-input text-xs"
              />
            </div>
          </section>
        </div>

        {/* Right Live Sheet Preview */}
        <div className="xl:col-span-6">
          <div className="sticky top-20 rounded-2xl border border-slate-200 bg-white p-8 text-slate-900 shadow-card">
            <div
              className={`border-b-2 pb-4 ${
                resume.template_id === "classic_ats"
                  ? "border-slate-900 text-center"
                  : resume.template_id === "executive_minimal"
                  ? "border-sky-600"
                  : "border-brand-600"
              }`}
            >
              <h2
                className={`text-2xl font-extrabold tracking-tight ${
                  resume.template_id === "modern_clean"
                    ? "text-brand-700"
                    : "text-slate-900"
                }`}
              >
                {resume.full_name || "Your Full Name"}
              </h2>
              {resume.headline && (
                <p className="mt-0.5 text-sm font-semibold text-slate-700">
                  {resume.headline}
                </p>
              )}
              <p className="mt-1.5 text-xs text-slate-500">
                {[
                  resume.email,
                  resume.phone,
                  resume.location,
                  resume.linkedin_url,
                  resume.github_url,
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </p>
            </div>

            <div className="mt-4 space-y-4 text-xs leading-relaxed">
              {resume.summary && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Professional Summary
                  </h4>
                  <p className="mt-1.5 text-slate-700">{resume.summary}</p>
                </div>
              )}

              {parsedSkills.length > 0 && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Technical Skills
                  </h4>
                  <p className="mt-1.5 text-slate-700">{parsedSkills.join(" · ")}</p>
                </div>
              )}

              {resume.education.length > 0 && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Education
                  </h4>
                  <ul className="mt-1.5 space-y-1">
                    {resume.education.map((edu, i) => (
                      <li key={i} className="flex justify-between gap-2">
                        <span>
                          <strong>{edu.institution}</strong> — {edu.degree}
                        </span>
                        <span className="text-slate-500">
                          {[edu.year, edu.grade].filter(Boolean).join(" · ")}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {resume.internships.length > 0 && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Internships &amp; Experience
                  </h4>
                  <div className="mt-1.5 space-y-2">
                    {resume.internships.map((exp, i) => (
                      <div key={i}>
                        <div className="flex justify-between font-semibold">
                          <span>
                            {exp.role} — {exp.company}
                          </span>
                          <span className="text-slate-500">{exp.duration}</span>
                        </div>
                        <ul className="ml-4 mt-1 list-disc space-y-0.5 text-slate-700">
                          {exp.highlights.filter(Boolean).map((b, bi) => (
                            <li key={bi}>{b}</li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {resume.projects.length > 0 && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Projects
                  </h4>
                  <div className="mt-1.5 space-y-2">
                    {resume.projects.map((p, i) => (
                      <div key={i}>
                        <p className="font-semibold">
                          {p.title}
                          {p.tech_stack && (
                            <span className="font-normal text-slate-500">
                              {" "}
                              | {p.tech_stack}
                            </span>
                          )}
                        </p>
                        {p.description && <p className="text-slate-700">{p.description}</p>}
                        <ul className="ml-4 mt-0.5 list-disc space-y-0.5 text-slate-700">
                          {p.highlights.filter(Boolean).map((b, bi) => (
                            <li key={bi}>{b}</li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {certsText.trim() && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Certifications
                  </h4>
                  <ul className="ml-4 mt-1.5 list-disc space-y-0.5 text-slate-700">
                    {certsText
                      .split("\n")
                      .filter((x) => x.trim())
                      .map((c, i) => (
                        <li key={i}>{c}</li>
                      ))}
                  </ul>
                </div>
              )}

              {achievementsText.trim() && (
                <div>
                  <h4 className="border-b border-slate-200 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    Achievements
                  </h4>
                  <ul className="ml-4 mt-1.5 list-disc space-y-0.5 text-slate-700">
                    {achievementsText
                      .split("\n")
                      .filter((x) => x.trim())
                      .map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
