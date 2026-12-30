"use client";

import React, { useState } from "react";
import { AlertCircle, CheckCircle2, Send } from "lucide-react";
import { submitContactLead } from "@/services/fmge_landing";

export function ConsultationForm() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [countryOfStudy, setCountryOfStudy] = useState("Russia");
  const [targetExamYear, setTargetExamYear] = useState("Dec 2026");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ticketId, setTicketId] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const data = await submitContactLead({
        name: name.trim(),
        email: email.trim(),
        country_of_study: countryOfStudy,
        target_exam_year: targetExamYear,
        message: message.trim(),
      });
      setTicketId(data.ticket_id);
      setName("");
      setEmail("");
      setMessage("");
    } catch (err: any) {
      setError(err?.message || "Failed to submit consultation request.");
    } finally {
      setSubmitting(false);
    }
  };

  if (ticketId) {
    return (
      <div className="p-8 rounded-3xl bg-slate-950/95 border border-emerald-800/80 shadow-2xl backdrop-blur-xl text-center space-y-4 text-white">
        <div className="w-14 h-14 rounded-full bg-emerald-950 border border-emerald-700 text-emerald-400 flex items-center justify-center mx-auto">
          <CheckCircle2 className="w-7 h-7" />
        </div>
        <h3 className="font-extrabold text-xl text-white">Consultation Request Logged</h3>
        <p className="text-xs text-slate-300 leading-relaxed">
          Your request is saved under ticket <strong className="text-teal-400">{ticketId}</strong>. Our FMGE academic team will reach out shortly.
        </p>
        <button
          type="button"
          onClick={() => setTicketId(null)}
          className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-bold text-xs transition-colors"
        >
          Submit Another Request
        </button>
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="p-7 sm:p-8 rounded-3xl bg-slate-950/95 border border-slate-800 shadow-2xl backdrop-blur-xl space-y-4 text-white"
    >
      <h3 className="font-extrabold text-xl text-white mb-2">Request Free Academic Consultation</h3>

      {error && (
        <div className="p-3 rounded-xl bg-rose-950/70 border border-rose-800 text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold text-slate-300 mb-1.5">Full Name</label>
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Your full name"
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-750 bg-slate-900 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
          />
        </div>
        <div>
          <label className="block text-xs font-bold text-slate-300 mb-1.5">Email Address</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-750 bg-slate-900 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold text-slate-300 mb-1.5">Country of Medical Study</label>
          <select
            value={countryOfStudy}
            onChange={(e) => setCountryOfStudy(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-750 bg-slate-900 text-xs text-slate-100 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
          >
            <option value="Russia">Russia</option>
            <option value="Georgia">Georgia</option>
            <option value="Philippines">Philippines</option>
            <option value="Uzbekistan">Uzbekistan</option>
            <option value="Kazakhstan">Kazakhstan</option>
            <option value="Ukraine">Ukraine</option>
            <option value="China">China</option>
            <option value="Other">Other</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-bold text-slate-300 mb-1.5">Target Exam Session</label>
          <select
            value={targetExamYear}
            onChange={(e) => setTargetExamYear(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-750 bg-slate-900 text-xs text-slate-100 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
          >
            <option value="Dec 2026">December 2026 FMGE</option>
            <option value="June 2027">June 2027 FMGE</option>
            <option value="NExT 2027">NExT 2027</option>
          </select>
        </div>
      </div>

      <div>
        <label className="block text-xs font-bold text-slate-300 mb-1.5">Message / Question</label>
        <textarea
          rows={3}
          required
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Tell us your current score or weak subjects..."
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-750 bg-slate-900 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
        />
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="w-full py-3 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-60 text-white font-bold text-xs shadow-lg shadow-teal-600/30 flex items-center justify-center gap-2 transition-all"
      >
        <span>{submitting ? "Submitting Request..." : "Submit Consultation Request"}</span>
        <Send className="w-4 h-4" />
      </button>
    </form>
  );
}
