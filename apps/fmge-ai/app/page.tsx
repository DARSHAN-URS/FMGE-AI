import React from "react";
import { HeroSection } from "@/components/hero/HeroSection";
import { SubjectsGrid } from "@/components/subjects/SubjectsGrid";
import { AIShowcase } from "@/components/ai/AIShowcase";
import { MockPreview } from "@/components/mocks/MockPreview";
import { SuccessStoriesSection } from "@/components/testimonials/SuccessStoriesSection";
import { PricingSection } from "@/components/pricing/PricingSection";
import { ConsultationForm } from "@/components/contact/ConsultationForm";
import { Mail, MessageSquare } from "lucide-react";

export default function HomePage() {
  return (
    <div className="space-y-0">
      {/* Hero Section with Dynamic Live Metrics */}
      <HeroSection />

      {/* 19 FMGE Medical Subjects Grid */}
      <SubjectsGrid />

      {/* Interactive AI Showcase (Tutor, Planner, Analytics) */}
      <AIShowcase />

      {/* 300-Q NBE CBT Mock Test Preview */}
      <MockPreview />

      {/* Real Student Success Stories */}
      <SuccessStoriesSection />

      {/* Subscription Pricing Plans */}
      <PricingSection />

      {/* Lead Generation & Contact Form Section */}
      <section className="py-20 bg-slate-900 text-white relative overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            
            <div className="lg:col-span-6 space-y-4">
              <span className="text-xs font-bold uppercase tracking-wider text-teal-400 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
                Academic Counseling
              </span>
              <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight">
                Have Questions About FMGE 2026 or NExT Eligibility?
              </h2>
              <p className="text-slate-300 text-base leading-relaxed">
                Connect directly with our senior medical faculty counselors. We help FMG students from Russia, Georgia, Philippines, Kazakhstan, Ukraine, and China structure custom 6-month revision roadmaps.
              </p>

              <div className="space-y-3 pt-4 text-sm text-slate-300">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-teal-950 border border-teal-800 flex items-center justify-center text-teal-400">
                    <MessageSquare className="w-4 h-4" />
                  </div>
                  <span>Instant WhatsApp Support: +91 98765 43210</span>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-teal-950 border border-teal-800 flex items-center justify-center text-teal-400">
                    <Mail className="w-4 h-4" />
                  </div>
                  <span>Academic Support Email: support@fmge.ai</span>
                </div>
              </div>
            </div>

            <div className="lg:col-span-6">
              <ConsultationForm />
            </div>

          </div>
        </div>
      </section>
    </div>
  );
}
