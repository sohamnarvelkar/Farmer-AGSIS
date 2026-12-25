import React, { useEffect, useState } from 'react';
import {
  Database, RefreshCw, Plus, CheckCircle, AlertTriangle,
  Trash2, Globe, Search, Shield, ExternalLink,
  Activity, Users, Clock, FileText
} from 'lucide-react';
import Navbar from '../components/Navbar';
import { useAuth } from '../context/AuthContext';
import { adminAPI } from '../services/api';

export default function AdminPage() {
  const { user } = useAuth();
  const isDemoAdmin = !!user?.is_demo;
  const [schemes, setSchemes] = useState<any[]>([]);
  const [kbStatus, setKbStatus] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<'usage' | 'kb' | 'schemes'>('usage');
  const [livePolling, setLivePolling] = useState(true);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // Add Scheme Form
  const [showAdd, setShowAdd] = useState(false);
  const [newScheme, setNewScheme] = useState({
    scheme_name: '',
    department: '',
    category: 'education',
    jurisdiction: 'state',
    applicable_state: 'maharashtra',
    description: '',
    benefits: '',
    eligibility_summary: '',
    official_portal_url: '',
    official_source_url: '',
  });

  // External Website Autonomous Extraction
  const [ingestSchemeId, setIngestSchemeId] = useState('AUTO');
  const [ingestUrl, setIngestUrl] = useState('');
  const [ingestResult, setIngestResult] = useState<any>(null);
  const [ingestLoading, setIngestLoading] = useState(false);
  const [syncLoading, setSyncLoading] = useState(false);
  const [syncResult, setSyncResult] = useState<any>(null);

  // RAG Query Tester
  const [ragQuery, setRagQuery] = useState('scholarship for undergraduate student in Maharashtra');
  const [ragCategory, setRagCategory] = useState('');
  const [ragResult, setRagResult] = useState<any>(null);
  const [ragLoading, setRagLoading] = useState(false);

  const loadAnalytics = async () => {
    try {
      const aRes = await adminAPI.analytics();
      setAnalytics(aRes.data);
    } catch {
      // ignore transient polling error
    }
  };

  const loadData = async () => {
    setLoading(true);
    try {
      const [sRes, kRes, aRes] = await Promise.all([
        adminAPI.listSchemes(),
        adminAPI.kbStatus(),
        adminAPI.analytics(),
      ]);
      const items = sRes.data.items || [];
      setSchemes(items);
      if (items.length > 0 && !ingestSchemeId) {
        setIngestSchemeId(items[0].id);
      }
      setKbStatus(kRes.data);
      setAnalytics(aRes.data);
    } catch (e: any) {
      setErrorMsg(e.response?.data?.detail || 'Failed to load admin data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!livePolling) return;
    const timer = setInterval(() => {
      loadAnalytics();
    }, 5000);
    return () => clearInterval(timer);
  }, [livePolling]);

  const handleRebuildIndex = async () => {
    setActionMsg('');
    setErrorMsg('');
    try {
      const res = await adminAPI.rebuildIndex(true);
      setActionMsg(`Rebuilt ChromaDB index: ${res.data.indexed_schemes}/${res.data.total_schemes} schemes (${res.data.total_chunks} chunks).`);
      await loadData();
    } catch (e: any) {
      setErrorMsg(e.response?.data?.detail || 'Rebuild failed');
    }
  };

  const handleVerify = async (id: string) => {
    try {
      await adminAPI.verifyScheme(id);
      setActionMsg(`Marked ${id} as VERIFIED and refreshed timestamp.`);
      await loadData();
    } catch (e: any) {
      setErrorMsg(e.response?.data?.detail || 'Verification failed');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await adminAPI.deleteScheme(id);
      setActionMsg(`Deleted scheme ${id} from DB and ChromaDB.`);
      await loadData();
    } catch (e: any) {
      setErrorMsg(e.response?.data?.detail || 'Delete failed');
    }
  };

  const handleCreateScheme = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg('');
    try {
      await adminAPI.createScheme(newScheme);
      setShowAdd(false);
      setNewScheme({
        scheme_name: '', department: '', category: 'education', jurisdiction: 'state',
        applicable_state: 'maharashtra', description: '', benefits: '',
        eligibility_summary: '', official_portal_url: '', official_source_url: '',
      });
      setActionMsg('Added new scheme to DB and indexed into ChromaDB.');
      await loadData();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to add scheme');
    }
  };

  const handleIngestUrl = async () => {
    if (!ingestUrl) return;
    setErrorMsg('');
    setIngestLoading(true);
    setIngestResult(null);
    try {
      const targetId = ingestSchemeId === 'AUTO' ? undefined : ingestSchemeId;
      const res = await adminAPI.ingestUrl(targetId, ingestUrl);
      setIngestResult(res.data);
      setActionMsg(
        `Fetched external website & autonomously extracted info for "${res.data.scheme_name}" (${res.data.chunks_indexed} chunks indexed).`
      );
      setIngestUrl('');
      await loadData();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'External URL extraction failed');
    } finally {
      setIngestLoading(false);
    }
  };

  const handleSyncOfficialSources = async () => {
    setErrorMsg('');
    setSyncLoading(true);
    setSyncResult(null);
    try {
      const res = await adminAPI.syncOfficialSources();
      setSyncResult(res.data);
      setActionMsg(res.data.message);
      await loadData();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Autonomous source sync failed');
    } finally {
      setSyncLoading(false);
    }
  };

  const handleRagQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    setRagLoading(true);
    setErrorMsg('');
    try {
      const res = await adminAPI.queryRag({
        query: ragQuery,
        category: ragCategory || undefined,
        state: 'maharashtra',
        top_k: 4,
      });
      setRagResult(res.data);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'RAG query failed');
    } finally {
      setRagLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 pb-16">
      <Navbar />
      <div className="page-container">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
          <div>
            <h1 className="page-title flex items-center gap-3">
              <Database className="w-7 h-7 sm:w-8 sm:h-8 text-teal-600 shrink-0" />
              <span>Scheme Knowledge Base &amp; RAG Admin</span>
            </h1>
            <p className="page-subtitle">
              Manage verified Maharashtra &amp; Central schemes, ingest official PDFs/URLs, track source freshness, and rebuild ChromaDB indexes.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setShowAdd(!showAdd)}
              disabled={isDemoAdmin}
              title={isDemoAdmin ? 'Disabled in Demo Admin (Read-Only) mode' : undefined}
              className="btn-teal text-sm py-2.5 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Plus className="w-4 h-4" /> Add Scheme
            </button>
            <button
              onClick={handleRebuildIndex}
              className="btn-primary text-sm py-2.5"
            >
              <RefreshCw className="w-4 h-4" /> Rebuild Vector Index
            </button>
          </div>
        </div>

        {isDemoAdmin && (
          <div className="mb-4 p-3.5 bg-saffron-50 border border-saffron-300 rounded-xl text-saffron-900 text-xs sm:text-sm flex items-center justify-between flex-wrap gap-2">
            <div className="flex items-center gap-2">
              <span className="badge-saffron font-bold">DEMO MODE</span>
              <span>You are viewing the Admin Dashboard in <strong>Read-Only Demo Mode</strong>. Destructive or write operations are disabled.</span>
            </div>
          </div>
        )}

        {actionMsg && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-xl text-green-800 text-sm flex items-center gap-2">
            <CheckCircle className="w-4 h-4 flex-shrink-0" /> {actionMsg}
          </div>
        )}
        {errorMsg && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-xl text-red-800 text-sm flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" /> {errorMsg}
          </div>
        )}

        {/* Admin Section Tabs & Live Toggle */}
        <div className="flex flex-wrap items-center justify-between gap-3 mb-6 bg-white p-2 rounded-2xl border border-gray-200 shadow-sm">
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'usage', label: '1. Real-Time Usage & Actions' },
              { id: 'kb', label: '2. Knowledge Base & RAG' },
              { id: 'schemes', label: `3. Manage Schemes (${schemes.length})` },
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all ${
                  activeTab === tab.id
                    ? 'bg-navy-800 text-white shadow-sm'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2 px-2">
            <button
              onClick={() => setLivePolling(v => !v)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                livePolling
                  ? 'bg-green-50 text-green-700 border-green-200'
                  : 'bg-gray-50 text-gray-600 border-gray-200'
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${livePolling ? 'bg-green-500 animate-pulse' : 'bg-gray-400'}`} />
              {livePolling ? 'LIVE (5s)' : 'Paused'}
            </button>
            <button
              onClick={loadAnalytics}
              className="p-1.5 rounded-lg text-gray-500 hover:text-navy-800 hover:bg-gray-100"
              title="Refresh analytics now"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Real-Time Usage & Actions View */}
        {activeTab === 'usage' && (
          <div className="space-y-6 mb-8">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="card p-4">
                <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                  <span>Registered Users</span>
                  <Users className="w-4 h-4 text-navy-600" />
                </div>
                <div className="text-2xl font-bold text-navy-900">{analytics?.summary?.total_users ?? 0}</div>
                <div className="text-xs text-teal-700 mt-1">
                  {analytics?.summary?.active_users_24h ?? 0} active in 24h
                </div>
              </div>
              <div className="card p-4">
                <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                  <span>Tracked Actions</span>
                  <Activity className="w-4 h-4 text-teal-600" />
                </div>
                <div className="text-2xl font-bold text-teal-700">{analytics?.summary?.total_actions ?? 0}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {analytics?.summary?.actions_last_hour ?? 0} in last hour
                </div>
              </div>
              <div className="card p-4">
                <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                  <span>Citizen Profiles</span>
                  <Shield className="w-4 h-4 text-blue-600" />
                </div>
                <div className="text-2xl font-bold text-navy-900">{analytics?.summary?.total_profiles ?? 0}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {analytics?.summary?.total_assessments ?? 0} assessments stored
                </div>
              </div>
              <div className="card p-4">
                <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                  <span>OCR Documents</span>
                  <FileText className="w-4 h-4 text-saffron-600" />
                </div>
                <div className="text-2xl font-bold text-saffron-600">{analytics?.summary?.total_documents ?? 0}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {analytics?.summary?.confirmed_documents ?? 0} confirmed by citizens
                </div>
              </div>
            </div>

            <div className="grid lg:grid-cols-3 gap-6">
              {/* Action Breakdown */}
              <div className="card">
                <h3 className="font-bold text-navy-900 mb-4 flex items-center gap-2">
                  <Activity className="w-5 h-5 text-teal-600" /> Top User Actions
                </h3>
                {analytics?.action_breakdown?.length > 0 ? (
                  <div className="space-y-2.5">
                    {analytics.action_breakdown.map((item: any) => (
                      <div key={item.action} className="flex items-center justify-between text-xs sm:text-sm p-2.5 bg-gray-50 rounded-xl">
                        <span className="font-medium text-navy-900 truncate">{item.action.replace(/_/g, ' ')}</span>
                        <span className="badge-teal font-bold">{item.count}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-gray-500">No user actions recorded yet.</p>
                )}
              </div>

              {/* Recent Users & Stored Citizen Data */}
              <div className="card lg:col-span-2 overflow-x-auto">
                <h3 className="font-bold text-navy-900 mb-4 flex items-center gap-2">
                  <Users className="w-5 h-5 text-navy-700" /> Registered Users &amp; Stored Citizen Data
                </h3>
                <table className="w-full text-left border-collapse text-xs sm:text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 text-gray-500">
                      <th className="py-2 pr-3 font-semibold">User</th>
                      <th className="py-2 pr-3 font-semibold">Role</th>
                      <th className="py-2 pr-3 font-semibold">Stored Profile Data</th>
                      <th className="py-2 font-semibold">Completion</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(analytics?.recent_users || []).map((u: any) => (
                      <tr key={u.id} className="border-b border-gray-100 last:border-0 align-top">
                        <td className="py-2.5 pr-3">
                          <div className="font-medium text-navy-900">{u.full_name || u.email}</div>
                          <div className="text-xs text-gray-400">{u.email}</div>
                        </td>
                        <td className="py-2.5 pr-3">
                          <span className={
                            u.role === 'admin' ? 'badge-teal' :
                            u.role === 'demo' ? 'badge-saffron' : 'badge-blue'
                          }>
                            {u.role}
                          </span>
                        </td>
                        <td className="py-2.5 pr-3 text-xs text-gray-600">
                          {u.profile ? (
                            <div className="space-y-0.5">
                              <div>
                                <span className="capitalize">{u.profile.occupation || '—'}</span>
                                {u.profile.age ? `, ${u.profile.age}y` : ''}
                                {u.profile.gender ? ` (${u.profile.gender})` : ''}
                                {u.profile.caste_category ? ` • ${u.profile.caste_category}` : ''}
                              </div>
                              <div className="text-gray-500 capitalize">
                                {u.profile.district ? `${u.profile.district}, ` : ''}{u.profile.state || '—'}
                                {u.profile.annual_income ? ` • ₹${Number(u.profile.annual_income).toLocaleString('en-IN')}/yr` : ''}
                              </div>
                            </div>
                          ) : (
                            <span className="text-gray-400 italic">No profile saved yet</span>
                          )}
                        </td>
                        <td className="py-2.5 font-medium text-gray-700 whitespace-nowrap">
                          {u.profile_completion}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Live Action Feed */}
            <div className="card overflow-x-auto">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-navy-900 flex items-center gap-2">
                  <Clock className="w-5 h-5 text-navy-700" /> Real-Time User Activity Feed
                </h3>
                <span className="text-xs text-gray-400">
                  Last updated: {analytics?.generated_at ? new Date(analytics.generated_at).toLocaleTimeString() : '-'}
                </span>
              </div>
              {analytics?.recent_actions?.length > 0 ? (
                <table className="w-full text-left border-collapse text-xs sm:text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 text-gray-500">
                      <th className="py-2 pr-3 font-semibold">Time</th>
                      <th className="py-2 pr-3 font-semibold">User</th>
                      <th className="py-2 pr-3 font-semibold">Action</th>
                      <th className="py-2 pr-3 font-semibold">Endpoint</th>
                      <th className="py-2 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analytics.recent_actions.map((log: any) => (
                      <tr key={log.id} className="border-b border-gray-100 last:border-0 hover:bg-gray-50/70">
                        <td className="py-2 pr-3 text-xs text-gray-500 whitespace-nowrap">
                          {log.created_at ? new Date(log.created_at).toLocaleTimeString() : '-'}
                        </td>
                        <td className="py-2 pr-3">
                          <span className="font-medium text-gray-800">{log.user_email}</span>
                          <span className="ml-1.5 badge-gray text-[10px]">{log.user_role}</span>
                        </td>
                        <td className="py-2 pr-3 font-semibold text-navy-800 whitespace-nowrap">
                          {log.action.replace(/_/g, ' ')}
                        </td>
                        <td className="py-2 pr-3 text-xs text-gray-500 font-mono">
                          {log.method} {log.path}
                        </td>
                        <td className="py-2 whitespace-nowrap">
                          <span className={log.status_code < 400 ? 'badge-green' : 'badge-red'}>
                            {log.status_code}
                          </span>
                          {log.duration_ms !== null && log.duration_ms !== undefined && (
                            <span className="ml-1.5 text-[11px] text-gray-400">{log.duration_ms}ms</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="text-sm text-gray-500 py-4">No activity logs yet. Actions appear here automatically as users interact with AGSIS.</p>
              )}
            </div>
          </div>
        )}

        {/* Status Cards (KB Tab) */}
        {activeTab === 'kb' && (
        <>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="card p-4">
            <div className="text-xs text-gray-500">DB Schemes</div>
            <div className="text-2xl font-bold text-navy-900">{kbStatus?.database_schemes ?? schemes.length}</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-gray-500">ChromaDB Vector Chunks</div>
            <div className="text-2xl font-bold text-teal-700">{kbStatus?.document_count ?? 0}</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-gray-500">Collection Status</div>
            <div className="text-lg font-bold text-green-700 capitalize">{kbStatus?.status || 'loading'}</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-gray-500">Stale (&gt;180d / Unchecked)</div>
            <div className="text-2xl font-bold text-saffron-600">{kbStatus?.stale_scheme_count ?? 0}</div>
          </div>
        </div>

        {/* Add Scheme Modal/Panel */}
        {showAdd && (
          <form onSubmit={handleCreateScheme} className="card mb-6 space-y-4 border-2 border-teal-200">
            <h2 className="text-lg font-bold text-navy-900">Add New Verified Scheme</h2>
            <div className="grid md:grid-cols-2 gap-4">
              <input required placeholder="Scheme Name *" value={newScheme.scheme_name} onChange={e => setNewScheme({ ...newScheme, scheme_name: e.target.value })} className="input" />
              <input placeholder="Department" value={newScheme.department} onChange={e => setNewScheme({ ...newScheme, department: e.target.value })} className="input" />
              <select value={newScheme.category} onChange={e => setNewScheme({ ...newScheme, category: e.target.value })} className="input">
                <option value="education">Education</option>
                <option value="agriculture">Agriculture</option>
                <option value="healthcare">Healthcare</option>
                <option value="women_empowerment">Women Empowerment</option>
                <option value="housing">Housing</option>
                <option value="skill_development">Skill Development</option>
                <option value="social_security">Social Security</option>
              </select>
              <select value={newScheme.jurisdiction} onChange={e => setNewScheme({ ...newScheme, jurisdiction: e.target.value })} className="input">
                <option value="state">State (Maharashtra)</option>
                <option value="central">Central</option>
              </select>
              <input placeholder="Official Portal URL (e.g. https://mahadbt.maharashtra.gov.in)" value={newScheme.official_portal_url} onChange={e => setNewScheme({ ...newScheme, official_portal_url: e.target.value })} className="input" />
              <input placeholder="Official Source URL" value={newScheme.official_source_url} onChange={e => setNewScheme({ ...newScheme, official_source_url: e.target.value })} className="input" />
            </div>
            <textarea placeholder="Description" value={newScheme.description} onChange={e => setNewScheme({ ...newScheme, description: e.target.value })} className="input" rows={2} />
            <textarea placeholder="Eligibility Summary" value={newScheme.eligibility_summary} onChange={e => setNewScheme({ ...newScheme, eligibility_summary: e.target.value })} className="input" rows={2} />
            <div className="flex gap-2">
              <button type="submit" className="btn-primary text-sm py-2">Save & Index</button>
              <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary text-sm py-2">Cancel</button>
            </div>
          </form>
        )}

        {/* Autonomous External Website & Official Sources Extraction */}
        <div className="grid md:grid-cols-2 gap-6 mb-6">
          <div className="card">
            <h3 className="font-bold text-navy-900 mb-2 flex items-center gap-2">
              <Globe className="w-5 h-5 text-teal-600" /> Autonomous External Website Extractor
            </h3>
            <p className="text-xs text-gray-500 mb-3">
              Fetch an official government webpage or remote PDF URL and autonomously extract scheme name, benefits, eligibility, and required documents into the Knowledge Base &amp; ChromaDB.
            </p>
            <div className="space-y-3">
              <select value={ingestSchemeId} onChange={e => setIngestSchemeId(e.target.value)} className="input text-sm">
                <option value="AUTO">✨ Auto-Create New Scheme from External URL</option>
                {schemes.map(s => <option key={s.id} value={s.id}>Update: {s.scheme_name}</option>)}
              </select>
              <input
                placeholder="https://mahadbt.maharashtra.gov.in/..."
                value={ingestUrl}
                onChange={e => setIngestUrl(e.target.value)}
                className="input text-sm"
              />
              <button
                onClick={handleIngestUrl}
                disabled={!ingestUrl || ingestLoading}
                className="btn-teal text-sm py-2 w-full"
              >
                {ingestLoading ? 'Fetching & Extracting...' : 'Fetch & Autonomously Extract Info'}
              </button>
            </div>
            {ingestResult?.extracted_info && (
              <div className="mt-4 p-3.5 bg-teal-50 border border-teal-200 rounded-xl text-xs space-y-1.5">
                <div className="font-bold text-navy-900">Extracted: {ingestResult.extracted_info.scheme_name}</div>
                <div><strong>Category:</strong> {ingestResult.extracted_info.category} | <strong>Chunks Indexed:</strong> {ingestResult.chunks_indexed}</div>
                {ingestResult.extracted_info.benefits && (
                  <div><strong>Benefits:</strong> {ingestResult.extracted_info.benefits}</div>
                )}
                {ingestResult.extracted_info.required_documents?.length > 0 && (
                  <div>
                    <strong>Detected Documents:</strong>{' '}
                    {ingestResult.extracted_info.required_documents.map((d: any) => d.document_name).join(', ')}
                  </div>
                )}
                {ingestResult.extracted_links?.length > 0 && (
                  <div className="pt-1.5 border-t border-teal-200/70">
                    <strong>Fetched Links ({ingestResult.extracted_links.length}):</strong>
                    <div className="mt-1 space-y-1 max-h-28 overflow-y-auto">
                      {ingestResult.extracted_links.slice(0, 6).map((lk: any, idx: number) => (
                        <div key={idx} className="flex items-center gap-1.5">
                          <ExternalLink className="w-3 h-3 text-teal-700 shrink-0" />
                          <a href={lk.url} target="_blank" rel="noreferrer" className="text-teal-800 underline truncate">
                            {lk.title || lk.url}
                          </a>
                          {lk.is_official && <span className="badge-green text-[10px]">Official</span>}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="card flex flex-col justify-between">
            <div>
              <h3 className="font-bold text-navy-900 mb-2 flex items-center gap-2">
                <RefreshCw className="w-5 h-5 text-navy-700" /> Autonomous Official Sources Sync
              </h3>
              <p className="text-xs text-gray-500 mb-4 leading-relaxed">
                Automatically crawl each stored scheme&apos;s official `.gov.in` / `.nic.in` source URL, extract updated eligibility and benefit details, refresh verification timestamps, and re-index ChromaDB.
              </p>
              {syncResult && (
                <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl text-xs text-navy-900 space-y-1 mb-4">
                  <div><strong>Synced:</strong> {syncResult.synced_count} scheme(s) | <strong>Errors:</strong> {syncResult.error_count}</div>
                  {syncResult.synced?.slice(0, 4).map((s: any) => (
                    <div key={s.scheme_id} className="text-teal-800">
                      ✓ {s.scheme_id}: {s.chunks_indexed} chunks, {s.detected_documents} docs
                    </div>
                  ))}
                </div>
              )}
            </div>
            <button
              onClick={handleSyncOfficialSources}
              disabled={syncLoading}
              className="btn-primary text-sm py-2.5 w-full"
            >
              <RefreshCw className={`w-4 h-4 ${syncLoading ? 'animate-spin' : ''}`} />
              {syncLoading ? 'Syncing Official Websites...' : 'Sync All Official Websites'}
            </button>
          </div>
        </div>

        {/* RAG Retrieval Tester */}
        <div className="card mb-6">
          <h3 className="font-bold text-navy-900 mb-3 flex items-center gap-2">
            <Search className="w-5 h-5 text-navy-700" /> Semantic RAG Retrieval & Evidence Verification Tester
          </h3>
          <form onSubmit={handleRagQuery} className="flex flex-wrap gap-2 mb-4">
            <input value={ragQuery} onChange={e => setRagQuery(e.target.value)} className="input flex-1 text-sm" placeholder="Ask a question..." />
            <select value={ragCategory} onChange={e => setRagCategory(e.target.value)} className="input w-auto text-sm">
              <option value="">All Categories</option>
              <option value="education">Education</option>
              <option value="agriculture">Agriculture</option>
              <option value="healthcare">Healthcare</option>
              <option value="women_empowerment">Women Empowerment</option>
            </select>
            <button type="submit" disabled={ragLoading} className="btn-primary text-sm py-2">
              {ragLoading ? 'Retrieving...' : 'Run RAG Query'}
            </button>
          </form>

          {ragResult && (
            <div className="space-y-3">
              <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl text-sm text-navy-900 whitespace-pre-wrap">
                {ragResult.answer}
              </div>
              <div className="grid md:grid-cols-2 gap-3">
                {ragResult.retrieved_chunks?.map((c: any, idx: number) => (
                  <div key={idx} className="p-3 bg-gray-50 border border-gray-200 rounded-xl text-xs">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-bold text-navy-900">{c.scheme_id} ({c.section})</span>
                      <span className="badge-teal">Score: {c.relevance_score}</span>
                    </div>
                    <p className="text-gray-600 line-clamp-3 mb-2">{c.excerpt}</p>
                    <div className="flex items-center justify-between text-gray-500">
                      <span>{c.is_official_source ? '✓ Official Domain' : '⚠ Unverified Domain'}</span>
                      <span>{c.is_fresh ? 'Fresh' : '⚠ Stale'}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
        </>
        )}

        {/* Schemes Management Table */}
        {activeTab === 'schemes' && (
        <div className="card overflow-x-auto">
          <h3 className="font-bold text-navy-900 mb-4">Stored Scheme Records ({schemes.length})</h3>
          {loading ? (
            <p className="text-sm text-gray-500">Loading schemes...</p>
          ) : (
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase">
                  <th className="py-2 pr-3">Scheme</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Freshness</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {schemes.map(s => (
                  <tr key={s.id}>
                    <td className="py-3 pr-3">
                      <div className="font-semibold text-navy-900">{s.scheme_name}</div>
                      <div className="text-xs text-gray-400">{s.id}</div>
                    </td>
                    <td className="py-3 pr-3 capitalize">{s.category?.replace(/_/g, ' ')}</td>
                    <td className="py-3 pr-3">
                      {s.official_source_url ? (
                        <a href={s.official_source_url} target="_blank" rel="noreferrer" className="text-teal-600 hover:underline inline-flex items-center gap-1 text-xs">
                          Official <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : <span className="text-xs text-gray-400">None</span>}
                    </td>
                    <td className="py-3 pr-3">
                      {s.is_fresh ? (
                        <span className="badge-green">Fresh ({s.days_since_verified}d)</span>
                      ) : (
                        <span className="badge-yellow">Stale / Unchecked</span>
                      )}
                    </td>
                    <td className="py-3 text-right space-x-2">
                      <button
                        onClick={() => handleVerify(s.id)}
                        disabled={isDemoAdmin}
                        className="text-xs text-teal-700 hover:underline font-medium inline-flex items-center gap-1 disabled:opacity-40 disabled:cursor-not-allowed"
                      >
                        <Shield className="w-3.5 h-3.5" /> Verify
                      </button>
                      <button
                        onClick={() => handleDelete(s.id)}
                        disabled={isDemoAdmin}
                        className="text-xs text-red-600 hover:underline font-medium inline-flex items-center gap-1 disabled:opacity-40 disabled:cursor-not-allowed"
                      >
                        <Trash2 className="w-3.5 h-3.5" /> Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        )}
      </div>
    </div>
  );
}
