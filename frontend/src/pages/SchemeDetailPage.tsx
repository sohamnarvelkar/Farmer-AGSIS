import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  ArrowLeft, ExternalLink, Shield, CheckCircle, FileText, 
  Clock, Building, Award, AlertCircle, Share2, Bookmark
} from 'lucide-react';
import Navbar from '../components/Navbar';
import { schemesAPI } from '../services/api';

export default function SchemeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [scheme, setScheme] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const fetchDetail = async () => {
      if (!id) return;
      try {
        const res = await schemesAPI.get(id);
        setScheme(res.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Scheme details not found');
      } finally {
        setLoading(false);
      }
    };
    fetchDetail();
  }, [id]);

  const handleShare = () => {
    navigator.clipboard.writeText(window.location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-4xl mx-auto px-4 py-12 text-center">
          <div className="w-12 h-12 border-4 border-navy-700 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-600">Loading scheme information...</p>
        </div>
      </div>
    );
  }

  if (error || !scheme) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-4xl mx-auto px-4 py-12 text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold text-navy-900 mb-2">Scheme Not Found</h2>
          <p className="text-gray-600 mb-6">{error || 'The requested scheme could not be retrieved.'}</p>
          <Link to="/schemes" className="btn-primary">Back to Schemes</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        {/* Navigation Breadcrumb */}
        <div className="flex items-center justify-between mb-6">
          <Link to="/schemes" className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-navy-800 font-medium transition-colors">
            <ArrowLeft className="w-4 h-4" /> Back to Schemes
          </Link>
          <div className="flex items-center gap-2">
            <button
              onClick={handleShare}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-200 text-sm font-medium text-gray-700 hover:bg-gray-100 transition-colors"
            >
              <Share2 className="w-4 h-4" /> {copied ? 'Link Copied!' : 'Share'}
            </button>
          </div>
        </div>

        {/* Scheme Header Card */}
        <div className="card mb-6">
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <span className="badge-blue capitalize">{scheme.category?.replace(/_/g, ' ')}</span>
            <span className="badge-gray capitalize">{scheme.jurisdiction} Government</span>
            {scheme.applicable_state && scheme.applicable_state !== 'all' && (
              <span className="badge-teal capitalize">{scheme.applicable_state.replace(/_/g, ' ')}</span>
            )}
            <span className={scheme.verification_status === 'VERIFIED' ? 'badge-green' : 'badge-yellow'}>
              {scheme.verification_status === 'VERIFIED' ? '✓ Official Source Verified' : 'Verification Pending'}
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold text-navy-900 mb-2">{scheme.scheme_name}</h1>
          <p className="text-sm font-medium text-navy-700 flex items-center gap-1.5 mb-4">
            <Building className="w-4 h-4 text-gray-400" /> {scheme.department || 'Government Department'}
          </p>

          <p className="text-gray-700 text-base leading-relaxed mb-6">
            {scheme.description}
          </p>

          <div className="flex flex-wrap gap-4 pt-4 border-t border-gray-100">
            {scheme.official_portal_url && (
              <a
                href={scheme.official_portal_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary inline-flex items-center gap-2"
              >
                Go to Official Portal <ExternalLink className="w-4 h-4" />
              </a>
            )}
            <Link to="/workflow" className="btn-teal inline-flex items-center gap-2">
              Assess My Eligibility
            </Link>
          </div>
        </div>

        {/* Benefits Section */}
        {scheme.benefits && (
          <div className="card mb-6 border-l-4 border-teal-500">
            <h2 className="text-lg font-bold text-navy-900 mb-3 flex items-center gap-2">
              <Award className="w-5 h-5 text-teal-600" /> Benefits & Financial Assistance
            </h2>
            <p className="text-gray-700 whitespace-pre-line leading-relaxed">{scheme.benefits}</p>
            {scheme.benefit_amount && (
              <div className="mt-3 inline-block px-3 py-1.5 bg-teal-50 text-teal-800 rounded-lg text-sm font-semibold">
                Stated Amount: ₹{scheme.benefit_amount.toLocaleString('en-IN')}
                {scheme.benefit_amount_verified ? ' (Verified from guideline)' : ' (Unverified reference)'}
              </div>
            )}
          </div>
        )}

        {/* Eligibility Criteria */}
        <div className="card mb-6">
          <h2 className="text-lg font-bold text-navy-900 mb-4 flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-600" /> Eligibility Criteria
          </h2>
          {scheme.eligibility_summary ? (
            <div className="p-4 bg-gray-50 rounded-xl mb-4 text-gray-700 leading-relaxed text-sm">
              {scheme.eligibility_summary}
            </div>
          ) : null}

          {scheme.eligibility_rules && Object.keys(scheme.eligibility_rules).length > 0 && (
            <div className="grid sm:grid-cols-2 gap-3 text-sm">
              {scheme.eligibility_rules.max_annual_income && (
                <div className="p-3 border border-gray-100 rounded-xl bg-white">
                  <span className="text-gray-500 block text-xs">Income Threshold</span>
                  <span className="font-semibold text-gray-800">≤ ₹{scheme.eligibility_rules.max_annual_income.toLocaleString('en-IN')}/year</span>
                </div>
              )}
              {scheme.eligibility_rules.min_age && (
                <div className="p-3 border border-gray-100 rounded-xl bg-white">
                  <span className="text-gray-500 block text-xs">Age Minimum</span>
                  <span className="font-semibold text-gray-800">≥ {scheme.eligibility_rules.min_age} years</span>
                </div>
              )}
              {scheme.eligibility_rules.max_age && (
                <div className="p-3 border border-gray-100 rounded-xl bg-white">
                  <span className="text-gray-500 block text-xs">Age Maximum</span>
                  <span className="font-semibold text-gray-800">≤ {scheme.eligibility_rules.max_age} years</span>
                </div>
              )}
              {scheme.eligibility_rules.min_education && (
                <div className="p-3 border border-gray-100 rounded-xl bg-white">
                  <span className="text-gray-500 block text-xs">Minimum Education</span>
                  <span className="font-semibold text-gray-800 capitalize">{scheme.eligibility_rules.min_education.replace(/_/g, ' ')}</span>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Required Documents */}
        <div className="card mb-6">
          <h2 className="text-lg font-bold text-navy-900 mb-4 flex items-center gap-2">
            <FileText className="w-5 h-5 text-navy-700" /> Required Documents
          </h2>
          {scheme.required_documents && scheme.required_documents.length > 0 ? (
            <ul className="space-y-2.5">
              {scheme.required_documents.map((doc: any, i: number) => {
                const name = typeof doc === 'string' ? doc : doc.name;
                const desc = typeof doc === 'object' ? doc.description : '';
                return (
                  <li key={i} className="flex items-start gap-3 p-3 bg-gray-50 rounded-xl">
                    <div className="w-2 h-2 rounded-full bg-navy-600 mt-2 flex-shrink-0" />
                    <div>
                      <span className="font-semibold text-gray-800 text-sm">{name}</span>
                      {desc && <p className="text-xs text-gray-500 mt-0.5">{desc}</p>}
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="text-gray-500 text-sm">Please check the official portal guidelines for document requirements.</p>
          )}
        </div>

        {/* Application Procedure */}
        {scheme.application_procedure && (
          <div className="card mb-6">
            <h2 className="text-lg font-bold text-navy-900 mb-3">Application Procedure</h2>
            <div className="p-4 bg-gray-50 rounded-xl text-sm text-gray-700 whitespace-pre-line leading-relaxed">
              {scheme.application_procedure}
            </div>
          </div>
        )}

        {/* Transparency & Source Attribution Disclaimer */}
        <div className="card bg-amber-50/70 border-amber-200">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-700 flex-shrink-0 mt-0.5" />
            <div className="text-xs text-amber-900 space-y-1">
              <p className="font-semibold">Official Source Verification Notice:</p>
              <p>
                AGSIS retrieves scheme information from publicly available official gazettes, department portals and guidelines.
                {scheme.official_source_url && (
                  <span> Source: <a href={scheme.official_source_url} target="_blank" rel="noopener noreferrer" className="underline font-medium text-amber-800">{scheme.source_title || scheme.official_source_url}</a>.</span>
                )}
              </p>
              <p className="text-amber-800">
                AGSIS does not guarantee scheme approval, submit applications or charge any processing fees.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
