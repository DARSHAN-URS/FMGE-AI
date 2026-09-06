"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ProductSwitcher } from "@healthcare-suite/ui";
import { Stethoscope, Menu, X, Sun, Moon, ArrowRight, ShieldCheck } from "lucide-react";

const WORKSPACE_ROUTES = [
  "/dashboard", "/analytics", "/planner", "/clinical-cases",
  "/images", "/bookmarks", "/notes", "/achievements",
  "/institution", "/admin", "/profile", "/revision",
  "/certificates", "/settings", "/subscription"
];

export function Navbar() {
  const pathname = usePathname();
  const [isScrolled, setIsScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(false);

  // Do not render public marketing navbar on authenticated app workspace pages or simulation
  const isWorkspace = WORKSPACE_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(route + "/")
  ) || pathname.includes("/session") || pathname.includes("/simulation");

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  if (isWorkspace) {
    return null;
  }

  const toggleDarkMode = () => {
    if (darkMode) {
      document.documentElement.classList.remove("dark");
      setDarkMode(false);
    } else {
      document.documentElement.classList.add("dark");
      setDarkMode(true);
    }
  };

  const navLinks = [
    { label: "19 Subjects", href: "/syllabus" },
    { label: "QBank", href: "/qbank" },
    { label: "CBT Mocks", href: "/mocks" },
    { label: "AI Tutor", href: "/ai-tutor" },
    { label: "Pricing", href: "/pricing" },
    { label: "Contact", href: "/contact" },
  ];

  return (
    <header
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        isScrolled
          ? "bg-slate-950/95 backdrop-blur-md shadow-lg py-3 border-b border-slate-800"
          : "bg-slate-950/80 backdrop-blur-sm py-4 border-b border-slate-850"
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-4">
        {/* Brand & Suite Switcher */}
        <div className="flex items-center gap-3 shrink-0">
          <Link href="/" className="flex items-center gap-2 group">
            <div className="w-9 h-9 rounded-xl bg-teal-600 dark:bg-teal-500 flex items-center justify-center text-white shadow-md shadow-teal-500/20 group-hover:scale-105 transition-transform shrink-0">
              <Stethoscope className="w-5 h-5" />
            </div>
            <span className="font-black text-xl tracking-tight text-white flex items-center gap-1">
              FMGE <span className="gradient-text">AI</span>
            </span>
          </Link>

          {/* Product Switcher */}
          <div className="hidden sm:block border-l border-slate-800 pl-3">
            <React.Suspense fallback={null}>
              <ProductSwitcher currentProduct="FMGE" />
            </React.Suspense>
          </div>
        </div>

        {/* Desktop Navigation Links */}
        <nav className="hidden lg:flex items-center gap-5">
          {navLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="text-xs font-semibold text-slate-300 hover:text-teal-400 transition-colors py-1"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        {/* Right CTA Actions */}
        <div className="hidden md:flex items-center gap-3 shrink-0">
          <button
            onClick={toggleDarkMode}
            className="p-2 rounded-xl text-slate-300 hover:bg-slate-800 transition-colors"
            aria-label="Toggle Theme"
          >
            {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
          </button>

          <Link
            href="/login"
            className="text-xs font-bold text-slate-200 hover:text-teal-400 px-3 py-2 transition-colors"
          >
            Log In
          </Link>

          <Link
            href="/register"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-bold text-xs shadow-md shadow-teal-600/30 hover:shadow-teal-600/50 transition-all"
          >
            <span>Start Free Practice</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {/* Mobile Hamburger Menu button */}
        <div className="flex md:hidden items-center gap-2">
          <button
            onClick={toggleDarkMode}
            className="p-2 rounded-lg text-slate-600 dark:text-slate-300"
          >
            {darkMode ? <Sun className="w-5 h-5 text-amber-400" /> : <Moon className="w-5 h-5" />}
          </button>
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-lg text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile Menu Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-4 py-6 shadow-xl space-y-4">
          <div className="pb-3 border-b border-slate-100 dark:border-slate-800">
            <React.Suspense fallback={null}>
              <ProductSwitcher currentProduct="FMGE" />
            </React.Suspense>
          </div>
          <div className="flex flex-col space-y-3">
            {navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className="text-base font-medium text-slate-700 dark:text-slate-200 hover:text-teal-600 py-1"
              >
                {link.label}
              </Link>
            ))}
          </div>
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex flex-col gap-3">
            <Link
              href="/login"
              onClick={() => setMobileMenuOpen(false)}
              className="w-full text-center py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 font-semibold text-slate-700 dark:text-slate-200"
            >
              Log In
            </Link>
            <Link
              href="/register"
              onClick={() => setMobileMenuOpen(false)}
              className="w-full text-center py-2.5 rounded-lg bg-teal-600 text-white font-semibold shadow-md shadow-teal-600/20"
            >
              Start Free Trial
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
