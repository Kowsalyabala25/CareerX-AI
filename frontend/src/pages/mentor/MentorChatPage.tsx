import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  Bot,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  User as UserIcon,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { LLMStatusBanner } from "../../components/ui/LLMStatusBanner";
import { mentorService } from "../../services/careerxService";
import type { MentorSession } from "../../types/api";

const PROMPT_STARTERS = [
  "Based on my weak topics and coding history, what should I focus on this week?",
  "Which programming language should I prioritize for backend SDE placements and why?",
  "Explain Dynamic Programming state transitions with a simple mental model.",
  "Build a 30-day placement preparation strategy around my current readiness score.",
];

export function MentorChatPage() {
  const [sessions, setSessions] = useState<MentorSession[]>([]);
  const [activeSession, setActiveSession] = useState<MentorSession | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const loadSessions = useCallback(async (selectId?: number) => {
    try {
      const list = await mentorService.listSessions();
      setSessions(list);
      if (list.length === 0) {
        const created = await mentorService.createSession("Career Mentor Session");
        setSessions([created]);
        setActiveSession(created);
      } else {
        const target =
          (selectId ? list.find((s) => s.id === selectId) : null) ?? list[0];
        const full = await mentorService.getSession(target.id);
        setActiveSession(full);
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load mentor sessions.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeSession?.messages.length, sending]);

  const handleNewSession = async () => {
    setError(null);
    try {
      const created = await mentorService.createSession("Career Mentor Session");
      setSessions((prev) => [created, ...prev]);
      setActiveSession(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create session.");
    }
  };

  const handleSelectSession = async (sessionId: number) => {
    setError(null);
    try {
      const full = await mentorService.getSession(sessionId);
      setActiveSession(full);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load conversation.");
    }
  };

  const handleDeleteSession = async (sessionId: number) => {
    await mentorService.deleteSession(sessionId);
    await loadSessions();
  };

  const sendText = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || !activeSession || sending) return;
    setSending(true);
    setError(null);
    try {
      const reply = await mentorService.sendMessage(activeSession.id, trimmed);
      setInput("");
      setActiveSession((prev) =>
        prev
          ? {
              ...prev,
              messages: [...prev.messages, reply.user_message, reply.assistant_message],
            }
          : prev
      );
      const updatedList = await mentorService.listSessions();
      setSessions(updatedList);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "AI Mentor request failed. Verify LLM configuration."
      );
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void sendText(input);
  };

  if (loading) {
    return <div className="cx-card h-[540px] animate-pulse p-6" />;
  }

  return (
    <div className="space-y-4 animate-fade-up">
      <LLMStatusBanner />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Conversation History Sidebar */}
        <aside className="cx-card flex flex-col p-4 lg:col-span-4 xl:col-span-3">
          <button
            type="button"
            onClick={() => void handleNewSession()}
            className="cx-btn-primary w-full text-xs"
          >
            <MessageSquarePlus className="h-4 w-4" />
            New Mentor Conversation
          </button>

          <p className="mt-4 px-1 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Saved Conversations ({sessions.length})
          </p>

          <ul className="mt-2 flex-1 space-y-1.5 overflow-y-auto">
            {sessions.map((s) => {
              const isSelected = activeSession?.id === s.id;
              return (
                <li
                  key={s.id}
                  className={`group flex items-center justify-between gap-2 rounded-xl border px-3 py-2.5 text-xs transition-colors ${
                    isSelected
                      ? "border-brand-500 bg-brand-50/70 text-brand-800 dark:bg-brand-500/15 dark:text-brand-200"
                      : "border-transparent hover:bg-slate-50 dark:hover:bg-slate-800/60"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => void handleSelectSession(s.id)}
                    className="min-w-0 flex-1 truncate text-left font-medium"
                  >
                    {s.title}
                  </button>
                  {sessions.length > 1 && (
                    <button
                      type="button"
                      onClick={() => void handleDeleteSession(s.id)}
                      aria-label="Delete session"
                      className="rounded p-1 text-slate-400 opacity-70 hover:text-rose-500 group-hover:opacity-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        </aside>

        {/* Chat Workspace */}
        <section className="cx-card flex h-[600px] flex-col overflow-hidden lg:col-span-8 xl:col-span-9">
          <div className="flex items-center justify-between border-b border-slate-200/80 px-5 py-3.5 dark:border-slate-800">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  CareerX AI Mentor
                </h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Personalized with your profile, coding submissions, quiz accuracy &amp; interviews
                </p>
              </div>
            </div>
            <Badge tone="brand">Context-Aware AI</Badge>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {activeSession && activeSession.messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <Sparkles className="h-8 w-8 text-brand-500" />
                <h3 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                  Ask your AI Career Mentor anything
                </h3>
                <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
                  Every response uses your live CareerX AI readiness metrics, recent submissions, and repeated mistakes.
                </p>
                <div className="mt-5 grid w-full max-w-2xl grid-cols-1 gap-2.5 sm:grid-cols-2">
                  {PROMPT_STARTERS.map((starter) => (
                    <button
                      key={starter}
                      type="button"
                      onClick={() => void sendText(starter)}
                      className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 text-left text-xs text-slate-700 transition-colors hover:border-brand-400 hover:bg-brand-50/50 dark:border-slate-800 dark:bg-surface-elevatedDark/50 dark:text-slate-200 dark:hover:border-brand-500/40"
                    >
                      {starter}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              activeSession?.messages.map((msg) => {
                const isUser = msg.role === "user";
                return (
                  <div
                    key={msg.id}
                    className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                  >
                    {!isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white">
                        <Bot className="h-4 w-4" />
                      </div>
                    )}
                    <div
                      className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                        isUser
                          ? "bg-brand-600 text-white"
                          : "border border-slate-200/80 bg-slate-50/80 text-slate-800 dark:border-slate-800 dark:bg-surface-elevatedDark dark:text-slate-100"
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                      {!isUser && msg.model_used && (
                        <p className="mt-2 font-mono text-[10px] text-slate-400">
                          Generated by {msg.model_used}
                        </p>
                      )}
                    </div>
                    {isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200">
                        <UserIcon className="h-4 w-4" />
                      </div>
                    )}
                  </div>
                );
              })
            )}
            {sending && (
              <div className="flex justify-start gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="flex items-center gap-2 rounded-2xl border border-slate-200/80 bg-slate-50/80 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:bg-surface-elevatedDark dark:text-slate-300">
                  <Loader2 className="h-4 w-4 animate-spin text-brand-500" />
                  <span>CareerX AI Mentor is analyzing your profile and generating a response...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {error && (
            <div className="mx-5 mb-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
              {error}
            </div>
          )}

          <form
            onSubmit={handleSubmit}
            className="flex items-center gap-2.5 border-t border-slate-200/80 p-4 dark:border-slate-800"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about career paths, DSA concepts, language choices, or prep strategy..."
              disabled={sending}
              className="cx-input flex-1"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="cx-btn-primary shrink-0"
            >
              <Send className="h-4 w-4" />
              {sending ? "Thinking..." : "Send"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
