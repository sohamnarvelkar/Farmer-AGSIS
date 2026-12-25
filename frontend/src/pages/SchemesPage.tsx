import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Search, Filter, ChevronRight, ExternalLink, Shield, AlertCircle } from 'lucide-react';
import Navbar from '../components/Navbar';
import { useLang } from '../context/LangContext';
import { schemesAPI } from '../services/api';

const CATEGORIES = [
  { value: '', label: 'All Agricultural Categories' },
  { value: 'income_support', label: 'Income Support (PM-KISAN / Namo)' },
  { value: 'crop_insurance', label: 'Crop Insurance (PMFBY)' },
  { value: 'credit_subsidy', label: 'KCC & Credit Subsidy' },
  { value: 'irrigation', label: 'Micro-Irrigation & Water (PMKSY / PoCRA)' },
  { value: 'solar_energy', label: 'Solar Pumps (PM-KUSUM)' },
  { value: 'mechanization', label: 'Farm Mechanization (SMAM)' },
  { value: 'soil_inputs', label: 'Soil Health & Organic Farming' },
  { value: 'pension_security', label: 'Farmer Pension (PM-KMY)' },
];

const JURISDICTIONS = [
  { value: '', label: 'Central & State' },
  { value: 'central', label: 'Central Government' },
  { value: 'state', label: 'State Government' },
];

export default function SchemesPage() {
  const { t } = useLang();
  const [searchParams, setSearchParams] = useSearchParams();
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState(searchParams.get('q') || '');
  const [category, setCategory] = useState(searchParams.get('category') || '');
  const [jurisdiction, setJurisdiction] = useState('');
  const [page, setPage] = useState(1);

  const fetchSchemes = useCallback(async () => {
    setLoading(true);
    try {
      const res = await schemesAPI.list({ q: q || undefined, category: category || undefined, jurisdiction: jurisdiction || undefined, page });
      setSchemes(res.data.items);
      setTotal(res.data.total);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [q, category, jurisdiction, page]);

  useEffect(() => { fetchSchemes(); }, [fetchSchemes]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchSchemes();
  };

  const categoryColors: Record<string, string> = {
    income_support: 'bg-green-100 text-green-700',
    crop_insurance: 'bg-teal-100 text-teal-700',
    credit_subsidy: 'bg-yellow-100 text-yellow-700',
    irrigation: 'bg-blue-100 text-blue-700',
    solar_energy: 'bg-orange-100 text-orange-700',
    mechanization: 'bg-purple-100 text-purple-700',
    soil_inputs: 'bg-emerald-100 text-emerald-700',
    pension_security: 'bg-indigo-100 text-indigo-700',
    agriculture: 'bg-green-100 text-green-700',
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="page-container">
        <div className="mb-6 sm:mb-8">
          <h1 className="page-title mb-1.5">{t('schemes.title')}</h1>
          <p className="page-subtitle">{t('schemes.subtitle')}</p>
          <div className="mt-3 flex items-start sm:items-center gap-2 text-xs sm:text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-xl px-3.5 py-2.5 leading-relaxed">
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-amber-600 mt-0.5 sm:mt-0" />
            <span>Scheme information is sourced from official government portals. Always verify at the official website before applying.</span>
          </div>
        </div>

        {/* Search & Filters */}
        <div className="card mb-6">
          <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3 mb-4">
            <div className="flex-1 relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                value={q}
                onChange={e => setQ(e.target.value)}
                placeholder={t('schemes.search_placeholder')}
                className="input pl-11"
              />
            </div>
            <button type="submit" className="btn-primary w-full sm:w-auto">{t('schemes.search_btn')}</button>
          </form>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:flex lg:flex-wrap gap-3">
            <select value={category} onChange={e => { setCategory(e.target.value); setPage(1); }} className="input w-full lg:w-auto text-sm py-2.5">
              {CATEGORIES.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
            <select value={jurisdiction} onChange={e => { setJurisdiction(e.target.value); setPage(1); }} className="input w-full lg:w-auto text-sm py-2.5">
              {JURISDICTIONS.map(j => <option key={j.value} value={j.value}>{j.label}</option>)}
            </select>
          </div>
        </div>

        {/* Results */}
        <div className="mb-4 text-sm text-gray-500">{total} scheme{total !== 1 ? 's' : ''} found</div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1,2,3,4,5,6].map(i => (
              <div key={i} className="card animate-pulse">
                <div className="h-4 bg-gray-200 rounded w-1/3 mb-3" />
                <div className="h-5 bg-gray-200 rounded w-3/4 mb-2" />
                <div className="h-3 bg-gray-100 rounded w-1/2 mb-3" />
                <div className="h-3 bg-gray-100 rounded w-full mb-2" />
                <div className="h-3 bg-gray-100 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : schemes.length === 0 ? (
          <div className="text-center py-16">
            <Search className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-700">No schemes found</h3>
            <p className="text-gray-500">Try a different search term or category</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {schemes.map((scheme: any) => (
              <div key={scheme.id} className="card hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between mb-3">
                  <span className={`badge ${categoryColors[scheme.category] || 'badge-gray'}`}>
                    {scheme.category?.replace(/_/g, ' ')}
                  </span>
                  <span className="text-xs text-gray-400">
                    {scheme.jurisdiction === 'central' ? 'Central' : 'State'}
                  </span>
                </div>
                <h3 className="font-bold text-navy-900 mb-1 line-clamp-2 text-sm">{scheme.scheme_name}</h3>
                <p className="text-gray-400 text-xs mb-2">{scheme.department}</p>
                <p className="text-gray-600 text-sm line-clamp-3 mb-3">{scheme.description}</p>

                {scheme.target_beneficiaries && scheme.target_beneficiaries.length > 0 && (
                  <div className="flex flex-wrap gap-1 mb-3">
                    {scheme.target_beneficiaries.slice(0, 3).map((t: string) => (
                      <span key={t} className="badge-blue text-xs">{t}</span>
                    ))}
                  </div>
                )}

                <div className="flex items-center gap-1 mb-3">
                  <Shield className="w-3.5 h-3.5 text-green-600" />
                  <span className="text-xs text-green-700 font-medium">
                    {scheme.verification_status === 'VERIFIED' ? 'Source Verified' : 'Pending Verification'}
                  </span>
                </div>

                <div className="flex gap-2">
                  <Link to={`/schemes/${scheme.id}`} className="flex-1 btn-primary text-sm py-2 justify-center">
                    View Details <ChevronRight className="w-3.5 h-3.5" />
                  </Link>
                  {scheme.official_portal_url && (
                    <a
                      href={scheme.official_portal_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="p-2 border border-gray-200 rounded-lg hover:bg-gray-50 text-gray-500 hover:text-gray-700 transition-colors"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
