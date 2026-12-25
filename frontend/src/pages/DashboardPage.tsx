import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Search, Brain, FileText, CheckCircle, AlertCircle,
  ArrowRight, TrendingUp, User, ChevronRight, MessageSquare
} from 'lucide-react';
import Navbar from '../components/Navbar';
import WorkflowStepper from '../components/WorkflowStepper';
import { useAuth } from '../context/AuthContext';
import { useLang } from '../context/LangContext';
import { profileAPI, schemesAPI } from '../services/api';

export default function DashboardPage() {
  const { user } = useAuth();
  const { t } = useLang();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<any>(null);
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [profRes, schRes] = await Promise.allSettled([
          profileAPI.get(),
          schemesAPI.list({ per_page: 4 }),
        ]);
        if (profRes.status === 'fulfilled') setProfile(profRes.value.data);
        if (schRes.status === 'fulfilled') setSchemes(schRes.value.data.items || []);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const profileCompletion = profile?.completion_percentage || 0;
  const hasProfile = !!profile && profileCompletion > 0;

  const workflowSteps = [
    {
      step: 1,
      title: t('dashboard.step1_title'),
      desc: hasProfile
        ? `${profileCompletion.toFixed(0)}% — ${t('dashboard.step1_desc')}`
        : t('dashboard.step1_desc'),
      to: '/profile',
      cta: t('dashboard.step1_cta'),
      icon: User,
      highlight: !hasProfile,
      badge: hasProfile ? `${profileCompletion.toFixed(0)}%` : '1',
    },
    {
      step: 2,
      title: t('dashboard.step2_title'),
      desc: t('dashboard.step2_desc'),
      to: '/workflow',
      cta: t('dashboard.step2_cta'),
      icon: Brain,
      highlight: hasProfile,
      badge: 'AI',
    },
    {
      step: 3,
      title: t('dashboard.step3_title'),
      desc: t('dashboard.step3_desc'),
      to: '/schemes',
      cta: t('dashboard.step3_cta'),
      icon: Search,
      highlight: false,
      badge: '12+',
    },
    {
      step: 4,
      title: t('dashboard.step4_title'),
      desc: t('dashboard.step4_desc'),
      to: '/documents',
      cta: t('dashboard.step4_cta'),
      icon: FileText,
      highlight: false,
      badge: 'OCR',
    },
    {
      step: 5,
      title: t('dashboard.step5_title'),
      desc: t('dashboard.step5_desc'),
      to: '/assistant',
      cta: t('dashboard.step5_cta'),
      icon: MessageSquare,
      highlight: false,
      badge: 'EN/HI/MR',
    },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="page-container">
        {/* Welcome */}
        <div className="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="page-title">
              {t('dashboard.welcome')}, {user?.full_name || user?.email?.split('@')[0]}!
            </h1>
            <p className="page-subtitle">
              {t('dashboard.subtitle')}
            </p>
          </div>
          <Link
            to={hasProfile ? '/workflow' : '/profile'}
            className="btn-primary text-sm py-2.5 w-full sm:w-auto"
          >
            {hasProfile ? t('dashboard.step2_cta') : t('dashboard.step1_cta')}
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        {user?.is_demo && (
          <div className="mb-6 p-3 bg-saffron-50 border border-saffron-200 rounded-xl text-saffron-800 text-sm flex items-center justify-between flex-wrap gap-2">
            <span>{t('demo.banner')}</span>
            <Link to="/demo" className="font-semibold underline text-saffron-900">
              Open Judge Demo Walkthrough →
            </Link>
          </div>
        )}

        {/* Workflow Stepper */}
        <WorkflowStepper profileComplete={hasProfile} />

        {/* Profile missing prompt */}
        {!loading && !profile && (
          <div className="card border-l-4 border-saffron-500 bg-saffron-50 mb-6">
            <div className="flex items-center gap-3 flex-wrap">
              <AlertCircle className="w-5 h-5 text-saffron-600 flex-shrink-0" />
              <div className="flex-1">
                <p className="font-semibold text-saffron-900">Step 1 Required: Set Up Your Citizen Profile</p>
                <p className="text-saffron-700 text-sm">Complete your Maharashtra profile so our 6 AI agents can evaluate your eligibility accurately.</p>
              </div>
              <Link to="/profile" className="btn-primary text-sm py-2">Create Profile</Link>
            </div>
          </div>
        )}

        {/* 5-Step Guided Workflow Grid */}
        <div className="mb-8">
          <h2 className="text-lg font-bold text-navy-900 mb-4">{t('dashboard.guided_title')}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {workflowSteps.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.step}
                  onClick={() => navigate(item.to)}
                  className={`card p-5 cursor-pointer flex flex-col justify-between transition-all ${
                    item.highlight
                      ? 'border-2 border-teal-500 bg-gradient-to-b from-teal-50/50 to-white shadow-md'
                      : 'hover:border-navy-200'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between mb-3">
                      <span className="w-7 h-7 rounded-full bg-navy-800 text-white text-xs font-bold flex items-center justify-center">
                        {item.step}
                      </span>
                      <span className={item.highlight ? 'badge-teal' : 'badge-gray'}>
                        {item.badge}
                      </span>
                    </div>
                    <Icon className="w-6 h-6 text-navy-700 mb-2" />
                    <h3 className="font-bold text-navy-900 text-sm mb-1">{item.title}</h3>
                    <p className="text-xs text-gray-500 leading-relaxed mb-4">{item.desc}</p>
                  </div>
                  <div className="flex items-center gap-1 text-xs font-semibold text-teal-700">
                    {item.cta} <ArrowRight className="w-3.5 h-3.5" />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Recent Schemes */}
        <div className="mb-8">
          <div className="flex items-center justify-between gap-4 mb-4">
            <h2 className="text-lg sm:text-xl font-bold text-navy-900">{t('dashboard.featured_title')}</h2>
            <Link to="/schemes" className="text-navy-600 hover:text-navy-800 text-sm font-medium inline-flex items-center gap-1 whitespace-nowrap">
              {t('dashboard.view_all')} <ChevronRight className="w-4 h-4" />
            </Link>
          </div>
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[1, 2, 3, 4].map(i => (
                <div key={i} className="card animate-pulse">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-3" />
                  <div className="h-3 bg-gray-100 rounded w-1/2 mb-2" />
                  <div className="h-3 bg-gray-100 rounded w-full mb-2" />
                  <div className="h-3 bg-gray-100 rounded w-2/3" />
                </div>
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {schemes.map((scheme: any) => (
                <SchemeCard key={scheme.id} scheme={scheme} />
              ))}
            </div>
          )}
        </div>

        {/* SDG / Impact */}
        <div className="card bg-gradient-to-br from-teal-50 to-blue-50 border-teal-100">
          <div className="flex items-start gap-4">
            <TrendingUp className="w-8 h-8 text-teal-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-bold text-navy-900 mb-2">Mission &amp; SDG Alignment</h3>
              <p className="text-gray-600 text-sm mb-3">
                AGSIS bridges the gap between eligible citizens and government welfare schemes through transparent, source-verified AI guidance.
              </p>
              <div className="flex flex-wrap gap-2">
                {['SDG 1 - No Poverty', 'SDG 4 - Education', 'SDG 3 - Health', 'SDG 10 - Equality'].map(sdg => (
                  <span key={sdg} className="badge-teal">{sdg}</span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function SchemeCard({ scheme }: { scheme: any }) {
  const categoryColors: Record<string, string> = {
    education: 'badge-blue',
    agriculture: 'badge-green',
    healthcare: 'badge-red',
    employment: 'badge-teal',
    housing: 'badge-saffron',
    social_security: 'badge-gray',
    women_empowerment: 'badge-yellow',
    skill_development: 'badge-blue',
  };

  return (
    <Link to={`/schemes/${scheme.id}`} className="card hover:shadow-md cursor-pointer block">
      <div className="flex items-start justify-between mb-2">
        <span className={categoryColors[scheme.category] || 'badge-gray'}>
          {scheme.category?.replace(/_/g, ' ')}
        </span>
        <span className={scheme.verification_status === 'VERIFIED' ? 'badge-green' : 'badge-yellow'}>
          {scheme.verification_status === 'VERIFIED' ? '✓ Verified' : 'Pending'}
        </span>
      </div>
      <h3 className="font-bold text-navy-900 mb-1 line-clamp-2">{scheme.scheme_name}</h3>
      <p className="text-gray-500 text-xs mb-2">{scheme.department}</p>
      <p className="text-gray-600 text-sm line-clamp-2">{scheme.description}</p>
      <div className="flex items-center gap-1 mt-3 text-navy-600 text-xs font-medium">
        View Details <ChevronRight className="w-3 h-3" />
      </div>
    </Link>
  );
}
