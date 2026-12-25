import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { 
  ArrowRight, Shield, Brain, FileSearch, Users, Globe, 
  CheckCircle, Award, BookOpen, Wheat, Heart, 
  Briefcase, Home, ChevronRight, AlertTriangle, Star
} from 'lucide-react';
import Navbar from '../components/Navbar';
import { useLang } from '../context/LangContext';
import { useAuth } from '../context/AuthContext';

const AGENTS = [
  { name: 'Farmer Profiling', icon: Users, color: 'bg-blue-500', desc: 'Normalizes landholding, crops & farm details' },
  { name: 'Scheme Discovery', icon: Search, color: 'bg-teal-500', desc: 'Semantic search across agricultural schemes' },
  { name: 'Eligibility Assessment', icon: CheckCircle, color: 'bg-green-500', desc: 'Deterministic land, age & category checks' },
  { name: 'Document Intelligence', icon: FileSearch, color: 'bg-purple-500', desc: 'OCR for 7/12, Khasra & bank records' },
  { name: 'Application Guidance', icon: ArrowRight, color: 'bg-orange-500', desc: 'Step-by-step KVK, CSC & portal roadmaps' },
  { name: 'Verification', icon: Shield, color: 'bg-red-500', desc: 'Official .gov.in portal verification' },
];

const CATEGORIES = [
  { name: 'Income Support (PM-KISAN)', icon: Wheat, color: 'bg-green-100 text-green-700' },
  { name: 'Crop Insurance (PMFBY)', icon: Shield, color: 'bg-teal-100 text-teal-700' },
  { name: 'KCC & Credit Subsidy', icon: Award, color: 'bg-yellow-100 text-yellow-700' },
  { name: 'Micro-Irrigation & Water', icon: Globe, color: 'bg-blue-100 text-blue-700' },
  { name: 'Solar Pumps (PM-KUSUM)', icon: Star, color: 'bg-orange-100 text-orange-700' },
  { name: 'Farm Mechanization', icon: Briefcase, color: 'bg-purple-100 text-purple-700' },
  { name: 'Soil Health & Organic', icon: Heart, color: 'bg-emerald-100 text-emerald-700' },
  { name: 'Farmer Pension (PM-KMY)', icon: Home, color: 'bg-indigo-100 text-indigo-700' },
];

function Search(props: any) {
  return (
    <svg {...props} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
    </svg>
  );
}

export default function LandingPage() {
  const { t } = useLang();
  const { isAuthenticated, user, loginDemo } = useAuth();
  const navigate = useNavigate();

  const handleDemo = async (role: 'citizen' | 'admin') => {
    try {
      await loginDemo(role);
      navigate(role === 'admin' ? '/admin' : '/dashboard');
    } catch {
      navigate('/login');
    }
  };

  return (
    <div className="min-h-screen bg-white">
      <Navbar />

      {/* Hero */}
      <section className="bg-gradient-to-br from-navy-800 via-navy-700 to-teal-700 text-white py-14 sm:py-20 lg:py-24 px-4">
        <div className="max-w-6xl mx-auto">
          <h1 className="text-3xl sm:text-5xl lg:text-6xl font-extrabold text-center mb-5 leading-tight tracking-tight">
            {t('hero.title')}
          </h1>
          <p className="text-base sm:text-xl text-navy-200 text-center max-w-3xl mx-auto mb-8 sm:mb-10 leading-relaxed">
            {t('hero.subtitle')}
          </p>
          <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 justify-center items-center flex-wrap">
            {isAuthenticated ? (
              <Link
                to={user?.is_admin ? '/admin' : '/dashboard'}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-7 py-3.5 bg-saffron-500 hover:bg-saffron-400 text-white font-bold rounded-xl text-base sm:text-lg transition-all shadow-lg hover:shadow-xl whitespace-nowrap"
              >
                Go to Dashboard <ArrowRight className="w-5 h-5" />
              </Link>
            ) : (
              <>
                <button
                  onClick={() => handleDemo('citizen')}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-7 py-3.5 bg-saffron-500 hover:bg-saffron-400 text-white font-bold rounded-xl text-base sm:text-lg transition-all shadow-lg hover:shadow-xl whitespace-nowrap"
                >
                  <Wheat className="w-5 h-5" /> Farmer Demo <ArrowRight className="w-5 h-5" />
                </button>
                <button
                  onClick={() => handleDemo('admin')}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-7 py-3.5 bg-navy-900/80 hover:bg-navy-900 border-2 border-navy-300/40 text-white font-bold rounded-xl text-base sm:text-lg transition-all shadow-lg whitespace-nowrap"
                >
                  <Shield className="w-5 h-5 text-saffron-400" /> Admin Demo
                </button>
              </>
            )}
          </div>

          {/* Stats */}
          <div className="grid grid-cols-3 gap-4 sm:gap-6 mt-12 sm:mt-16 max-w-2xl mx-auto">
            {[
              { n: '6', label: 'Agri AI Agents' },
              { n: '12+', label: 'Verified Farmer Schemes' },
              { n: '3', label: 'Languages (EN/HI/MR)' },
            ].map(({ n, label }) => (
              <div key={label} className="text-center">
                <div className="text-2xl sm:text-3xl font-black text-saffron-400">{n}</div>
                <div className="text-navy-300 text-xs sm:text-sm mt-1">{label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6-Agent Workflow Visualization */}
      <section className="py-20 px-4 bg-gray-50">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-navy-900 mb-4">
              6-Agent AI Orchestration
            </h2>
            <p className="text-gray-600 max-w-2xl mx-auto">
              AGSIS runs six specialized LangGraph agents in sequence, each with a defined role, 
              structured input/output, and independent error handling.
            </p>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            {AGENTS.map((agent, idx) => (
              <div key={agent.name} className="relative">
                <div className="card text-center hover:shadow-lg transition-shadow">
                  <div className={`w-12 h-12 ${agent.color} rounded-xl flex items-center justify-center mx-auto mb-3`}>
                    <agent.icon className="w-6 h-6 text-white" />
                  </div>
                  <div className="text-xs font-bold text-gray-800 mb-1">{agent.name}</div>
                  <div className="text-xs text-gray-500">{agent.desc}</div>
                  <div className="mt-2 text-xs font-mono text-gray-400">Agent {idx + 1}</div>
                </div>
                {idx < AGENTS.length - 1 && (
                  <ChevronRight className="hidden lg:block absolute -right-3 top-1/2 transform -translate-y-1/2 w-6 h-6 text-gray-300 z-10" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Scheme Categories */}
      <section className="py-20 px-4">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-navy-900 mb-4">Scheme Categories</h2>
            <p className="text-gray-600">Covering major central and state government welfare programmes</p>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {CATEGORIES.map(({ name, icon: Icon, color }) => (
              <Link
                key={name}
                to={`/schemes?category=${name.toLowerCase().split(' ')[0]}`}
                className="card flex items-center gap-3 hover:shadow-md cursor-pointer"
              >
                <div className={`w-10 h-10 ${color} rounded-lg flex items-center justify-center flex-shrink-0`}>
                  <Icon className="w-5 h-5" />
                </div>
                <span className="text-sm font-medium text-gray-800">{name}</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="py-20 px-4 bg-navy-900 text-white">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold mb-4">How AGSIS Works</h2>
          </div>
          <div className="grid md:grid-cols-4 gap-8">
            {[
              { step: '1', title: 'Create Profile', desc: 'Share basic information with your consent. We ask only what\'s needed.' },
              { step: '2', title: 'AI Discovery', desc: 'Six specialized agents search and rank relevant government schemes.' },
              { step: '3', title: 'Eligibility Check', desc: 'Deterministic rule evaluation shows condition-by-condition results.' },
              { step: '4', title: 'Get Guidance', desc: 'Personalized roadmap with verified official portals and document checklists.' },
            ].map(({ step, title, desc }) => (
              <div key={step} className="text-center">
                <div className="w-14 h-14 bg-teal-600 rounded-2xl flex items-center justify-center text-2xl font-black mx-auto mb-4">
                  {step}
                </div>
                <h3 className="text-lg font-bold mb-2">{title}</h3>
                <p className="text-navy-300 text-sm">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Privacy & Responsible AI */}
      <section className="py-16 px-4 bg-amber-50 border-y border-amber-100">
        <div className="max-w-4xl mx-auto">
          <div className="flex items-start gap-4">
            <AlertTriangle className="w-6 h-6 text-amber-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-bold text-amber-900 mb-2">Responsible AI & Important Disclaimer</h3>
              <ul className="text-amber-800 text-sm space-y-1">
                <li>• AGSIS provides <strong>indicative AI-assisted guidance only</strong>. We are not affiliated with any government authority.</li>
                <li>• All eligibility assessments are preliminary. Final eligibility and benefit approval rest with the government authority.</li>
                <li>• We do not fabricate schemes, deadlines, benefit amounts, or eligibility conditions.</li>
                <li>• Document uploads are temporary and not stored permanently. OCR does not authenticate documents.</li>
                <li>• We never submit applications or make payments on your behalf.</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-navy-900 text-navy-300 py-12 px-4">
        <div className="max-w-6xl mx-auto">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <Shield className="w-6 h-6 text-saffron-400" />
                <span className="text-white font-bold text-lg">SchemeSaarthi</span>
              </div>
              <p className="text-sm">Plain-Language Scheme Discovery &amp; Application Readiness Assistant</p>
              <p className="text-xs mt-2 text-navy-400">Central India Hackathon 4.0</p>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-3">Platform</h4>
              <ul className="space-y-2 text-sm">
                <li><Link to="/schemes" className="hover:text-white transition-colors">Browse Schemes</Link></li>
                <li><Link to="/demo" className="hover:text-white transition-colors">Try Demo</Link></li>
                <li><Link to="/login" className="hover:text-white transition-colors">Demo Portal</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-3">Official Sources</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="https://myscheme.gov.in" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">myscheme.gov.in</a></li>
                <li><a href="https://scholarships.gov.in" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">scholarships.gov.in</a></li>
                <li><a href="https://india.gov.in" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">india.gov.in</a></li>
              </ul>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-3">Disclaimer</h4>
              <p className="text-xs text-navy-400">
                AGSIS is an AI assistance tool developed for educational and research purposes. 
                It is not an official government portal. Always verify information at official government websites.
              </p>
            </div>
          </div>
          <div className="border-t border-navy-700 pt-8 text-center text-sm text-navy-500">
            © 2024 AGSIS — Autonomous Government Scheme Intelligence System. 
            Not affiliated with the Government of India or any state government.
          </div>
        </div>
      </footer>
    </div>
  );
}
