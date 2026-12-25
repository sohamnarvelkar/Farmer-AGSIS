import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Shield, AlertCircle, CheckCircle2, Sparkles, FileCheck2,
  Compass, ArrowRight, Loader2, Users, ShieldCheck, CheckCircle
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { loginDemo } = useAuth();
  const navigate = useNavigate();

  const [loadingRole, setLoadingRole] = useState<'citizen' | 'admin' | null>(null);
  const [toast, setToast] = useState<{ type: 'error' | 'success'; text: string } | null>(null);

  const handleDemoSelect = async (role: 'citizen' | 'admin') => {
    setToast(null);
    setLoadingRole(role);
    try {
      await loginDemo(role);
      setToast({
        type: 'success',
        text: `Entered ${role === 'admin' ? 'Admin' : 'Citizen'} Demo Mode. Redirecting...`,
      });
      navigate(role === 'admin' ? '/admin' : '/dashboard', { replace: true });
    } catch (err: any) {
      setToast({
        type: 'error',
        text: err.response?.data?.detail || 'Demo mode is currently unavailable.',
      });
    } finally {
      setLoadingRole(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      {/* Left Section: Branding & Information */}
      <aside className="lg:w-5/12 xl:w-1/2 bg-navy-900 text-white p-8 sm:p-12 lg:p-14 flex flex-col justify-between relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-1.5 bg-gradient-to-r from-saffron-500 via-white to-teal-500" />

        <div>
          <Link to="/" className="inline-flex items-center gap-3 group mb-10">
            <div className="w-11 h-11 rounded-xl bg-saffron-500 flex items-center justify-center shadow-sm">
              <Shield className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="text-xl font-bold tracking-tight text-white">SchemeSaarthi</div>
              <div className="text-xs text-navy-200">
                Plain-Language Scheme Discovery &amp; Application Readiness
              </div>
            </div>
          </Link>

          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-navy-800 border border-navy-700 text-xs font-medium text-saffron-300 mb-5">
            <ShieldCheck className="w-3.5 h-3.5" />
            Digital Governance &amp; Citizen Services
          </div>

          <h1 className="text-2xl sm:text-3xl xl:text-4xl font-bold leading-tight text-white mb-4">
            Making Government Schemes Accessible to Every Citizen.
          </h1>
          <p className="text-sm sm:text-base text-navy-200 leading-relaxed max-w-xl mb-8">
            SchemeSaarthi helps citizens discover verified Central and State welfare schemes, assess indicative
            eligibility transparently, prepare required documents with OCR assistance, and follow
            clear step-by-step application roadmaps.
          </p>

          <div className="space-y-4">
            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-navy-800/70 border border-navy-700/80">
              <div className="w-9 h-9 rounded-lg bg-teal-600/20 border border-teal-500/30 flex items-center justify-center shrink-0">
                <Compass className="w-5 h-5 text-teal-300" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">AI-Powered Scheme Discovery</h2>
                <p className="text-xs text-navy-200 mt-0.5">
                  Semantic RAG search over verified official government scheme records.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-navy-800/70 border border-navy-700/80">
              <div className="w-9 h-9 rounded-lg bg-saffron-500/20 border border-saffron-400/30 flex items-center justify-center shrink-0">
                <CheckCircle className="w-5 h-5 text-saffron-300" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">Intelligent Eligibility Assessment</h2>
                <p className="text-xs text-navy-200 mt-0.5">
                  Deterministic rule checks with plain-language explanations in EN, HI &amp; MR.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-navy-800/70 border border-navy-700/80">
              <div className="w-9 h-9 rounded-lg bg-blue-500/20 border border-blue-400/30 flex items-center justify-center shrink-0">
                <FileCheck2 className="w-5 h-5 text-blue-300" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">Document &amp; Application Readiness</h2>
                <p className="text-xs text-navy-200 mt-0.5">
                  OCR checklist verification and guided official portal roadmaps.
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-navy-800 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <svg width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true" className="shrink-0">
              <rect width="44" height="44" rx="10" fill="#1340b0" fillOpacity="0.45" />
              <path d="M22 9L32 14V21C32 27.2 27.7 32.8 22 34.5C16.3 32.8 12 27.2 12 21V14L22 9Z" stroke="#5eead4" strokeWidth="1.8" />
              <path d="M18 22L20.8 24.8L26.5 19" stroke="#fb923c" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <div className="text-xs text-navy-200 leading-snug">
              <div className="font-semibold text-white">Source-Verified Guidance</div>
              <div>Indicative AI assistance • Official portals only</div>
            </div>
          </div>
          <Link to="/schemes" className="text-xs font-semibold text-teal-300 hover:text-teal-200 whitespace-nowrap">
            Browse Schemes →
          </Link>
        </div>
      </aside>

      {/* Right Section: Demo-Only Entry Panel */}
      <main className="flex-1 flex items-center justify-center p-5 sm:p-8 lg:p-12">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-sm border border-gray-200 p-6 sm:p-8">
          <div className="mb-6">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-saffron-100 text-saffron-800 text-[11px] font-bold mb-2">
              <Sparkles className="w-3.5 h-3.5" /> DEMO MODE
            </span>
            <h2 className="text-2xl font-bold text-navy-900">Explore SchemeSaarthi Demo</h2>
            <p className="text-sm text-gray-500 mt-1">
              Select a demo role to explore the complete platform without creating an account.
            </p>
          </div>

          {toast && (
            <div
              role="alert"
              className={`flex items-start gap-2.5 p-3.5 rounded-xl mb-5 text-sm border ${
                toast.type === 'error'
                  ? 'bg-red-50 border-red-200 text-red-800'
                  : 'bg-green-50 border-green-200 text-green-800'
              }`}
            >
              {toast.type === 'error' ? (
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-600" />
              ) : (
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-green-600" />
              )}
              <span>{toast.text}</span>
            </div>
          )}

          <div className="space-y-4">
            <button
              type="button"
              disabled={loadingRole !== null}
              onClick={() => handleDemoSelect('citizen')}
              className="w-full text-left p-4 rounded-xl border-2 border-teal-200 bg-teal-50/30 hover:border-teal-500 hover:bg-teal-50 transition-all flex items-start gap-3.5 disabled:opacity-60"
            >
              <div className="w-11 h-11 rounded-xl bg-teal-600 text-white flex items-center justify-center shrink-0">
                {loadingRole === 'citizen' ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Users className="w-5 h-5" />
                )}
              </div>
              <div className="flex-1">
                <div className="font-bold text-navy-900 text-base flex items-center justify-between">
                  <span>Citizen Demo</span>
                  <ArrowRight className="w-4 h-4 text-teal-700" />
                </div>
                <p className="text-xs text-gray-600 mt-1 leading-relaxed">
                  Loads a sample Maharashtra student profile for AI scheme discovery, eligibility assessment, OCR document readiness, and application roadmap.
                </p>
              </div>
            </button>

            <button
              type="button"
              disabled={loadingRole !== null}
              onClick={() => handleDemoSelect('admin')}
              className="w-full text-left p-4 rounded-xl border-2 border-navy-200 bg-navy-50/30 hover:border-navy-600 hover:bg-navy-50 transition-all flex items-start gap-3.5 disabled:opacity-60"
            >
              <div className="w-11 h-11 rounded-xl bg-navy-800 text-white flex items-center justify-center shrink-0">
                {loadingRole === 'admin' ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Shield className="w-5 h-5 text-saffron-400" />
                )}
              </div>
              <div className="flex-1">
                <div className="font-bold text-navy-900 text-base flex items-center justify-between">
                  <span>Admin Demo (Read-Only)</span>
                  <ArrowRight className="w-4 h-4 text-navy-700" />
                </div>
                <p className="text-xs text-gray-600 mt-1 leading-relaxed">
                  Opens the Admin Dashboard with real-time user analytics, scheme records, and RAG testing. Destructive operations are disabled.
                </p>
              </div>
            </button>
          </div>

          <div className="mt-6 pt-5 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
            <span>Authenticated demo sessions</span>
            <Link to="/" className="text-navy-700 font-semibold hover:underline">
              ← Back to Home
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
