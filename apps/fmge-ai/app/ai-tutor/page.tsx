"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Bot, Send, Mic, MicOff, Volume2, Layers, BookOpen, AlertCircle, FileText } from "lucide-react";
import { sendTutorMessage } from "@/services/fmge_tutor";
import { authenticatedFetch } from "@/lib/api";
import { useAuth } from "@/components/common/AuthContext";

interface ChatMessage {
  id: string;
  sender: string;
  text: string;
  citations?: Array<{ source: string; chapter: string }>;
  followUps?: string[];
}

export default function AITutorWorkspacePage() {
  const { user } = useAuth();
  const [teachingMode, setTeachingMode] = useState("Professor Mode");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [inputMsg, setInputMsg] = useState("");
  const [sending, setSending] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recognitionRef = useRef<any>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "tutor",
      text: "Welcome to FMGE AI Medical Tutor. Ask a question on any of the 19 MBBS subjects, ECG findings, pharmacology mechanisms, or clinical vignettes.",
      citations: [],
      followUps: [],
    },
  ]);

  useEffect(() => {
    authenticatedFetch("/api/fmge/ai-tutor/conversations")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const latest = data?.conversations?.[0];
        if (latest && Array.isArray(latest.messages) && latest.messages.length > 0) {
          setConversationId(latest.id);
          setMessages(
            latest.messages.map((m: any, idx: number) => ({
              id: `hist-${idx}`,
              sender: m.sender === "user" ? "user" : "tutor",
              text: m.text,
              citations: m.citations || [],
              followUps: m.follow_ups || [],
            }))
          );
        }
      })
      .catch(() => {});
  }, []);

  const handleToggleVoiceInput = () => {
    setError(null);
    if (isRecording && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsRecording(false);
      return;
    }
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setError("Speech recognition is not supported in this browser. Please type your medical question.");
      return;
    }
    const recognition = new SpeechRec();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.onresult = (event: any) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        setInputMsg((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
      setIsRecording(false);
    };
    recognition.onerror = () => {
      setError("Microphone voice capture failed or was denied.");
      setIsRecording(false);
    };
    recognition.onend = () => setIsRecording(false);
    recognitionRef.current = recognition;
    setIsRecording(true);
    recognition.start();
  };

  const handleSpeakLatestReply = () => {
    const lastTutor = [...messages].reverse().find((m) => m.sender === "tutor");
    if (!lastTutor || typeof window === "undefined" || !("speechSynthesis" in window)) {
      setError("Text-to-speech playback is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(lastTutor.text));
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMsg.trim() || sending) return;

    const userText = inputMsg.trim();
    setInputMsg("");
    setError(null);
    setSending(true);
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, sender: "user", text: userText }]);

    try {
      const res: any = await authenticatedFetch("/api/fmge/ai-tutor/chat", {
        method: "POST",
        body: JSON.stringify({
          user_id: user?.id || "",
          message: userText,
          mode: teachingMode,
          conversation_id: conversationId || undefined,
        }),
      }).then(async (r) => {
        const json = await r.json();
        if (!r.ok) throw new Error(json.detail || `Tutor API error (HTTP ${r.status})`);
        return json;
      });

      if (res.conversation_id) setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: `t-${Date.now()}`,
          sender: "tutor",
          text: res.reply,
          citations: res.citations || [],
          followUps: res.follow_ups || [],
        },
      ]);
    } catch (err: any) {
      setError(err?.message || "AI Medical Tutor is unavailable.");
    } finally {
      setSending(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-6 max-w-7xl">
        <div className="glass-panel p-4 rounded-2xl border border-slate-200 dark:border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-extrabold text-base">AI Medical Tutor &amp; Doubt Solver</h1>
              <p className="text-xs text-slate-500">Backed by live LLM medical reasoning &amp; persisted conversation history</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link href="/ai-tutor/flashcards" className="px-3.5 py-1.5 rounded-xl border border-slate-200 text-xs font-bold flex items-center gap-1.5">
              <Layers className="w-4 h-4 text-teal-600" />
              <span>AI Flashcards</span>
            </Link>
            <Link href="/ai-tutor/quiz" className="px-3.5 py-1.5 rounded-xl border border-slate-200 text-xs font-bold flex items-center gap-1.5">
              <BookOpen className="w-4 h-4 text-amber-600" />
              <span>AI Quiz Generator</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 flex flex-col min-h-[540px]">
            <div className="flex-1 space-y-4 overflow-y-auto max-h-[420px] p-2">
              {messages.map((m) => (
                <div key={m.id} className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}>
                  <div
                    className={`p-4 rounded-2xl max-w-[90%] text-xs leading-relaxed space-y-2 ${
                      m.sender === "user"
                        ? "bg-teal-600 text-white"
                        : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
                    }`}
                  >
                    <p className="whitespace-pre-line">{m.text}</p>
                    {m.citations && m.citations.length > 0 && (
                      <div className="pt-2 border-t border-slate-200 dark:border-slate-800 text-[10px] text-slate-500">
                        {m.citations.map((c, ci) => (
                          <div key={ci}>• {c.source} ({c.chapter})</div>
                        ))}
                      </div>
                    )}
                  </div>
                  {m.followUps && m.followUps.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {m.followUps.map((fu, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => setInputMsg(fu)}
                          className="px-2.5 py-1 rounded-lg text-[10px] font-bold bg-teal-50 dark:bg-teal-950 text-teal-700 border border-teal-200"
                        >
                          + {fu}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
              {sending && <div className="text-xs text-teal-600">Generating clinical explanation...</div>}
            </div>

            <form onSubmit={handleSendMessage} className="flex gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <input
                type="text"
                value={inputMsg}
                onChange={(e) => setInputMsg(e.target.value)}
                placeholder="Ask any medical question..."
                className="flex-1 px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              />
              <button
                type="button"
                onClick={handleToggleVoiceInput}
                className={`p-3 rounded-xl border ${isRecording ? "bg-rose-600 text-white" : "bg-white dark:bg-slate-900 border-slate-200"}`}
                title="Voice Input"
              >
                {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              </button>
              <button
                type="button"
                onClick={handleSpeakLatestReply}
                className="p-3 rounded-xl border border-slate-200 bg-white dark:bg-slate-900"
                title="Read Aloud"
              >
                <Volume2 className="w-4 h-4" />
              </button>
              <button
                type="submit"
                disabled={sending}
                className="px-5 py-3 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5"
              >
                <Send className="w-4 h-4" />
                <span>Ask AI</span>
              </button>
            </form>
          </div>

          <div className="lg:col-span-4 space-y-4">
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
              <h4 className="font-bold text-xs">AI Teaching Mode</h4>
              {["Professor Mode", "Clinical Mode", "FMGE Exam Mode", "Rapid Revision Mode", "Socratic Method"].map((mode) => (
                <button
                  key={mode}
                  onClick={() => setTeachingMode(mode)}
                  className={`w-full text-left p-2.5 rounded-xl text-xs font-bold ${
                    teachingMode === mode ? "bg-teal-600 text-white" : "bg-white dark:bg-slate-900 border border-slate-200"
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
              <h4 className="font-bold text-xs">Export to Notes</h4>
              <Link href="/notes" className="w-full py-2 rounded-xl bg-slate-900 text-white text-xs font-bold flex items-center justify-center gap-1.5">
                <FileText className="w-3.5 h-3.5" />
                <span>Open Personal Notes</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </SidebarLayout>
  );
}
