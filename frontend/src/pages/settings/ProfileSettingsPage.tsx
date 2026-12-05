import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Save } from "lucide-react";
import { useTheme } from "../../contexts/ThemeContext";
import { profileService } from "../../services/careerxService";
import type { ProfileData } from "../../types/api";

export function ProfileSettingsPage() {
  const { setTheme } = useTheme();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedBanner, setSavedBanner] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    profileService
      .getProfile()
      .then((res) => {
        if (active) {
          setProfile(res);
          if (res.theme_preference === "light" || res.theme_preference === "dark") {
            setTheme(res.theme_preference);
          }
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load profile.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [setTheme]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    setSavedBanner(false);
    setError(null);
    try {
      const updated = await profileService.updateProfile({
        full_name: profile.full_name,
        college: profile.college,
        degree: profile.degree,
        branch: profile.branch,
        graduation_year: profile.graduation_year,
        target_role: profile.target_role,
        target_companies: profile.target_companies,
        preferred_language: profile.preferred_language,
        daily_study_goal_minutes: profile.daily_study_goal_minutes,
        theme_preference: profile.theme_preference,
      });
      setProfile(updated);
      if (
        updated.theme_preference === "light" ||
        updated.theme_preference === "dark"
      ) {
        setTheme(updated.theme_preference);
      }
      setSavedBanner(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  if (!profile) {
    return (
      <div className="cx-card p-6 text-sm text-rose-500">
        {error ?? "Profile not found."}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 animate-fade-up">
      <div className="cx-card p-6 sm:p-8">
        <div className="border-b border-slate-200/80 pb-5 dark:border-slate-800">
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
            Student Profile &amp; Career Preferences
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Changes save directly to the FastAPI backend and personalize your
            dashboard readiness targets.
          </p>
        </div>

        {savedBanner && (
          <div className="mt-5 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Profile and placement preferences saved.
          </div>
        )}

        {error && (
          <div className="mt-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Full Name
              </label>
              <input
                type="text"
                required
                value={profile.full_name}
                onChange={(e) =>
                  setProfile({ ...profile, full_name: e.target.value })
                }
                className="cx-input"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Email (Read-only)
              </label>
              <input
                type="email"
                disabled
                value={profile.email}
                className="cx-input opacity-70"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                College
              </label>
              <input
                type="text"
                value={profile.college}
                onChange={(e) =>
                  setProfile({ ...profile, college: e.target.value })
                }
                className="cx-input"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Branch
              </label>
              <input
                type="text"
                value={profile.branch}
                onChange={(e) =>
                  setProfile({ ...profile, branch: e.target.value })
                }
                className="cx-input"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Graduation Year
              </label>
              <input
                type="number"
                min={2024}
                max={2032}
                value={profile.graduation_year}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    graduation_year: Number(e.target.value),
                  })
                }
                className="cx-input"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Target Role
              </label>
              <input
                type="text"
                value={profile.target_role}
                onChange={(e) =>
                  setProfile({ ...profile, target_role: e.target.value })
                }
                className="cx-input"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Preferred Coding Language
              </label>
              <select
                value={profile.preferred_language}
                onChange={(e) =>
                  setProfile({ ...profile, preferred_language: e.target.value })
                }
                className="cx-input"
              >
                <option value="Python">Python</option>
                <option value="Java">Java</option>
                <option value="C++">C++</option>
                <option value="JavaScript">JavaScript / TypeScript</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Daily Study Goal (Minutes)
              </label>
              <input
                type="number"
                min={15}
                max={480}
                value={profile.daily_study_goal_minutes}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    daily_study_goal_minutes: Number(e.target.value),
                  })
                }
                className="cx-input"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Interface Theme Preference
              </label>
              <select
                value={profile.theme_preference}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    theme_preference: e.target.value as "light" | "dark" | "system",
                  })
                }
                className="cx-input"
              >
                <option value="dark">Dark Mode</option>
                <option value="light">Light Mode</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Target Companies / Tiers
            </label>
            <input
              type="text"
              value={profile.target_companies}
              onChange={(e) =>
                setProfile({ ...profile, target_companies: e.target.value })
              }
              className="cx-input"
            />
          </div>

          <div className="flex justify-end pt-2">
            <button type="submit" disabled={saving} className="cx-btn-primary">
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
