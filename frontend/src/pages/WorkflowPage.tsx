import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Brain, CheckCircle, AlertCircle, XCircle, HelpCircle,
  ChevronDown, ChevronRight, Loader, Shield, ExternalLink,
  FileText, MapPin, Upload, AlertTriangle
} from 'lucide-react';
import Navbar from '../components/Navbar';
import WorkflowStepper from '../components/WorkflowStepper';
import { useLang } from '../context/LangContext';
import { workflowAPI, documentsAPI, roadmapAPI } from '../services/api';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';

const AGENT_STEPS = [
  { key: 'CitizenProfilingAgent', label: 'Citizen Profiling', icon: '👤', desc: 'Validating and normalizing your profile' },
  { key: 'SchemeDiscoveryAgent', label: 'Scheme Discovery', icon: '🔍', desc: 'Searching scheme knowledge base' },
  { key: 'EligibilityAssessmentAgent', label: 'Eligibility Assessment', icon: '✅', desc: 'Evaluating eligibility conditions' },
  { key: 'DocumentIntelligenceAgent', label: 'Document Intelligence', icon: '📄', desc: 'Preparing document checklists' },
  { key: 'ApplicationGuidanceAgent', label: 'Application Guidance', icon: '🗺️', desc: 'Building application roadmaps' },
  { key: 'VerificationAgent', label: 'Verification', icon: '🛡️', desc: 'Verifying sources and quality control' },
];

function StatusIcon({ status }: { status: string }) {
  if (status === 'completed') return <CheckCircle className="w-5 h-5 text-green-500" />;
  if (status === 'running') return <Loader className="w-5 h-5 text-blue-500 animate-spin" />;
  if (status === 'error') return <XCircle className="w-5 h-5 text-red-500" />;
  return <div className="w-5 h-5 rounded-full border-2 border-gray-300" />;
}

function EligibilityBadge({ status }: { status: string }) {
  const map: Record<string, { cls: string; label: string }> = {
    ELIGIBLE: { cls: 'badge-green', label: '✓ Eligible (Indicative)' },
    POTENTIALLY_ELIGIBLE: { cls: 'badge-yellow', label: '~ Potentially Eligible' },
    NOT_ELIGIBLE: { cls: 'badge-red', label: '✗ Not Eligible' },
    INSUFFICIENT_INFO: { cls: 'badge-gray', label: '? Insufficient Info' },
  };
  const { cls, label } = map[status] || { cls: 'badge-gray', label: status };
  return <span className={`badge ${cls}`}>{label}</span>;
}

export default function WorkflowPage() {
  const { t, language } = useLang();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [runDemo, setRunDemo] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [expandedScheme, setExpandedScheme] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'eligibility' | 'documents' | 'roadmap' | 'verification' | 'agents'>('eligibility');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [ocrResult, setOcrResult] = useState<any>(null);
  const [ocrLoading, setOcrLoading] = useState(false);

  const runWorkflow = async (demo: boolean) => {
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const res = demo
        ? await workflowAPI.demo(language)
        : await workflowAPI.run({ language });
      setResult(res.data);
      setRunDemo(demo);
    } catch (err: any) {
      const msg =
        err.response?.data?.detail ||
        (err.code === 'ECONNABORTED'
          ? 'The AI workflow timed out waiting for the backend. Please try again.'
          : !err.response
          ? 'Cannot reach the backend server. Ensure uvicorn is running on port 8000.'
          : `Workflow failed (HTTP ${err.response.status}). Please check your profile and try again.`);
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const toggleRoadmapStep = async (schemeId: string, stepNumber: number, currentVal: boolean) => {
    const nextVal = !currentVal;
    try {
      await roadmapAPI.updateTask(schemeId, stepNumber, nextVal);
      setResult((prev: any) => {
        if (!prev) return prev;
        return {
          ...prev,
          application_roadmaps: prev.application_roadmaps.map((rm: any) =>
            rm.scheme_id !== schemeId
              ? rm
              : {
                  ...rm,
                  application_steps: rm.application_steps.map((st: any) =>
                    st.step_number === stepNumber ? { ...st, is_completed: nextVal } : st
                  ),
                }
          ),
        };
      });
    } catch {
      // Keep UI responsive even if session expired
    }
  };

  const handleOCR = async () => {
    if (!uploadFile) return;
    setOcrLoading(true);
    try {
      const res = await documentsAPI.analyze(uploadFile);
      setOcrResult(res.data);
    } catch (err: any) {
      setOcrResult({ error: err.response?.data?.detail || 'OCR processing failed' });
    } finally {
      setOcrLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        <WorkflowStepper profileComplete={true} />
        {/* Header */}
        <div className="mb-6 sm:mb-8">
          <h1 className="page-title flex items-center gap-3">
            <Brain className="w-7 h-7 sm:w-8 sm:h-8 text-navy-600 shrink-0" />
            <span>{t('workflow.title')}</span>
          </h1>
          <p className="page-subtitle">
            {t('workflow.subtitle')}
          </p>
        </div>

        {/* Controls */}
        {!result && !loading && (
          <div className="grid md:grid-cols-2 gap-4 sm:gap-6 mb-8">
            <div className="card border-2 border-navy-100 hover:border-navy-300 transition-colors flex flex-col justify-between">
              <div>
                <Brain className="w-9 h-9 text-navy-600 mb-3" />
                <h3 className="text-lg font-bold text-navy-900 mb-1">{t('workflow.run_mine')}</h3>
                <p className="text-gray-600 text-sm leading-relaxed mb-4">{t('workflow.run_mine_desc')}</p>
              </div>
              <button onClick={() => runWorkflow(false)} className="btn-primary w-full">
                {t('workflow.start_btn')}
              </button>
            </div>
            <div className="card border-2 border-saffron-100 hover:border-saffron-300 transition-colors flex flex-col justify-between">
              <div>
                <div className="text-3xl mb-3">🎓</div>
                <h3 className="text-lg font-bold text-navy-900 mb-1">{t('workflow.demo_title')}</h3>
                <p className="text-gray-600 text-sm leading-relaxed mb-3">{t('workflow.demo_desc')}</p>
                <div className="bg-saffron-50 border border-saffron-200 rounded-lg p-2.5 text-xs text-saffron-800 mb-4 leading-relaxed">
                  {t('demo.banner')}
                </div>
              </div>
              <button onClick={() => runWorkflow(true)} className="btn-teal w-full">
                {t('workflow.demo_btn')}
              </button>
            </div>
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="card mb-6">
            <h2 className="text-lg font-bold text-navy-900 mb-6 flex items-center gap-2">
              <Loader className="w-5 h-5 text-blue-500 animate-spin" /> Agent Execution in Progress...
            </h2>
            <div className="space-y-4">
              {AGENT_STEPS.map((agent, idx) => (
                <div key={agent.key} className="flex items-center gap-4">
                  <div className="text-2xl">{agent.icon}</div>
                  <div className="flex-1">
                    <div className="font-medium text-sm text-gray-800">{agent.label}</div>
                    <div className="text-xs text-gray-500">{agent.desc}</div>
                  </div>
                  <Loader className="w-4 h-4 text-blue-400 animate-spin opacity-50" />
                </div>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-start gap-3 p-4 bg-red-50 border border-red-200 rounded-xl mb-6">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-red-800 font-medium">Workflow Error</p>
              <p className="text-red-700 text-sm mt-1">{error}</p>
              <button onClick={() => navigate('/profile')} className="text-sm text-red-600 font-medium mt-2 hover:underline">
                Check your profile →
              </button>
            </div>
          </div>
        )}

        {result && (
          <>
            {/* Demo banner */}
            {runDemo && (
              <div className="p-3 bg-saffron-50 border border-saffron-200 rounded-xl mb-6 text-saffron-800 text-sm">
                <strong>⚠ DEMO MODE:</strong> {result.demo_disclaimer || 'Profile data is fictional. For demonstration only.'}
              </div>
            )}

            {/* Workflow Result Tabs */}
            <div className="flex flex-wrap gap-2 mb-6 bg-white p-2 rounded-2xl border border-gray-200 shadow-sm">
              {[
                { id: 'eligibility', label: `${t('workflow.tab_elig')} (${result.eligibility_results?.length || 0})` },
                { id: 'documents', label: `${t('workflow.tab_docs')} (${result.document_requirements?.length || 0})` },
                { id: 'roadmap', label: `${t('workflow.tab_roadmap')} (${result.application_roadmaps?.length || 0})` },
                { id: 'verification', label: t('workflow.tab_verify') },
                { id: 'agents', label: `${t('workflow.tab_agents')} (${result.agent_statuses?.length || 0})` },
              ].map((tab) => (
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

            {/* Agent Execution Timeline */}
            {activeTab === 'agents' && (
            <div className="card mb-6">
              <h2 className="text-lg font-bold text-navy-900 mb-5">🤖 Agent Execution Timeline</h2>
              <div className="space-y-3">
                {AGENT_STEPS.map(agent => {
                  const status = result.agent_statuses?.find((s: any) => s.agent_name === agent.key);
                  return (
                    <div key={agent.key} className="flex items-start gap-4 p-3 rounded-xl bg-gray-50">
                      <div className="text-xl">{agent.icon}</div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-0.5">
                          <span className="font-semibold text-sm text-gray-800">{agent.label}</span>
                          {status?.execution_time_ms && (
                            <span className="text-xs text-gray-400">{status.execution_time_ms}ms</span>
                          )}
                        </div>
                        {status?.output_summary && (
                          <p className="text-xs text-gray-600">{status.output_summary}</p>
                        )}
                        {status?.error && (
                          <p className="text-xs text-red-600">{status.error}</p>
                        )}
                      </div>
                      <StatusIcon status={status?.status || 'pending'} />
                    </div>
                  );
                })}
              </div>
              {result.agent_statuses?.length > 0 && (
                <div className="mt-6 pt-4 border-t border-gray-100">
                  <div className="text-xs font-semibold text-gray-500 mb-2">Agent Execution Latency (ms)</div>
                  <div className="h-44 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={result.agent_statuses.map((a: any) => ({ name: a.agent_name.replace('Agent', ''), ms: a.execution_time_ms || 0 }))}>
                        <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Bar dataKey="ms" fill="#0d9488" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>
            )}

            {/* Eligibility Results */}
            {activeTab === 'eligibility' && (
            <div className="card mb-6">
              <h2 className="text-lg font-bold text-navy-900 mb-5">✅ Eligibility Assessment</h2>
              {result.eligibility_results?.length === 0 ? (
                <p className="text-gray-500">No schemes assessed.</p>
              ) : (
                <div className="space-y-4">
                  {result.eligibility_results?.map((r: any) => (
                    <div key={r.scheme_id} className="border border-gray-100 rounded-xl overflow-hidden">
                      <button
                        onClick={() => setExpandedScheme(expandedScheme === r.scheme_id ? null : r.scheme_id)}
                        className="w-full flex items-center justify-between p-4 bg-gray-50 hover:bg-gray-100 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <EligibilityBadge status={r.overall_status} />
                          <span className="font-semibold text-sm text-navy-900">{r.scheme_name}</span>
                        </div>
                        {expandedScheme === r.scheme_id ? <ChevronDown className="w-4 h-4 text-gray-400" /> : <ChevronRight className="w-4 h-4 text-gray-400" />}
                      </button>
                      {expandedScheme === r.scheme_id && (
                        <div className="p-4 space-y-3">
                          {r.conditions?.map((cond: any, idx: number) => (
                            <div key={idx} className={`p-3 rounded-lg ${
                              cond.state === 'SATISFIED' ? 'bg-green-50 border border-green-100' :
                              cond.state === 'NOT_SATISFIED' ? 'bg-red-50 border border-red-100' :
                              cond.state === 'UNKNOWN' ? 'bg-yellow-50 border border-yellow-100' :
                              'bg-blue-50 border border-blue-100'
                            }`}>
                              <div className="flex items-center gap-2 mb-1">
                                {cond.state === 'SATISFIED' && <CheckCircle className="w-4 h-4 text-green-600" />}
                                {cond.state === 'NOT_SATISFIED' && <XCircle className="w-4 h-4 text-red-600" />}
                                {cond.state === 'UNKNOWN' && <HelpCircle className="w-4 h-4 text-yellow-600" />}
                                {cond.state === 'NEEDS_INTERPRETATION' && <AlertCircle className="w-4 h-4 text-blue-600" />}
                                <span className="font-medium text-sm">{cond.condition}</span>
                              </div>
                              <p className="text-xs text-gray-600">{cond.explanation}</p>
                              {cond.profile_value && cond.required_value && (
                                <div className="flex gap-4 mt-1 text-xs text-gray-500">
                                  <span>Your value: <strong>{cond.profile_value}</strong></span>
                                  <span>Required: <strong>{cond.required_value}</strong></span>
                                </div>
                              )}
                            </div>
                          ))}
                          {r.missing_information?.length > 0 && (
                            <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg">
                              <p className="text-xs font-semibold text-amber-800 mb-1">Missing Information:</p>
                              <ul className="text-xs text-amber-700 list-disc list-inside">
                                {r.missing_information.map((m: string, i: number) => <li key={i}>{m}</li>)}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
              <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
                <AlertTriangle className="w-3.5 h-3.5 inline mr-1" />
                {t('eligibility.disclaimer')}
              </div>
              <div className="mt-4 flex justify-end">
                <button onClick={() => setActiveTab('documents')} className="btn-teal text-sm py-2">
                  Next: Documents &amp; OCR →
                </button>
              </div>
            </div>
            )}

            {/* Document Requirements */}
            {activeTab === 'documents' && result.document_requirements?.length > 0 && (
              <div className="card mb-6">
                <h2 className="text-lg font-bold text-navy-900 mb-5">📄 Document Checklists</h2>
                {result.document_requirements.map((dr: any) => (
                  <div key={dr.scheme_id} className="mb-4">
                    <h3 className="font-semibold text-sm text-navy-800 mb-2">{dr.scheme_name}</h3>
                    <div className="space-y-2">
                      {dr.required_documents?.map((doc: any, i: number) => (
                        <div key={i} className="flex items-start gap-2 p-2 rounded-lg bg-gray-50">
                          <FileText className="w-4 h-4 text-gray-400 flex-shrink-0 mt-0.5" />
                          <div>
                            <span className="text-sm font-medium text-gray-800">{doc.name}</span>
                            <span className="ml-2 badge-red text-xs">Required</span>
                            {doc.description && <p className="text-xs text-gray-500 mt-0.5">{doc.description}</p>}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}

                {/* OCR Upload */}
                <div className="mt-5 p-4 border-2 border-dashed border-gray-200 rounded-xl">
                  <h4 className="font-semibold text-sm text-gray-800 mb-2 flex items-center gap-2">
                    <Upload className="w-4 h-4" /> Upload Document for OCR Analysis (Optional)
                  </h4>
                  <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg p-2 mb-3">
                    ⚠ OCR is for text extraction convenience only. AGSIS does not authenticate documents.
                    Files are deleted immediately after processing.
                  </p>
                  <div className="flex gap-2">
                    <input
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png"
                      onChange={e => setUploadFile(e.target.files?.[0] || null)}
                      className="text-sm text-gray-500 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-navy-50 file:text-navy-700 hover:file:bg-navy-100"
                    />
                    <button
                      onClick={handleOCR}
                      disabled={!uploadFile || ocrLoading}
                      className="btn-primary text-sm py-2"
                    >
                      {ocrLoading ? 'Processing...' : 'Analyze'}
                    </button>
                  </div>
                  {ocrResult && (
                    <div className="mt-3">
                      {ocrResult.error ? (
                        <p className="text-red-600 text-sm">{ocrResult.error}</p>
                      ) : (
                        <div className="p-3 bg-gray-50 rounded-lg">
                          <p className="text-xs text-gray-500 mb-1">
                            Confidence: {ocrResult.ocr_confidence?.toFixed(0) || 'N/A'}%
                          </p>
                          <pre className="text-xs text-gray-700 whitespace-pre-wrap max-h-40 overflow-y-auto">
                            {ocrResult.extracted_text || 'No text extracted'}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </div>
                <div className="mt-4 flex justify-between items-center flex-wrap gap-2">
                  <button onClick={() => navigate('/documents')} className="btn-secondary text-xs py-2">
                    Open Full Document Readiness Dashboard
                  </button>
                  <button onClick={() => setActiveTab('roadmap')} className="btn-teal text-sm py-2">
                    Next: Application Roadmap →
                  </button>
                </div>
              </div>
            )}

            {/* Application Roadmaps */}
            {activeTab === 'roadmap' && result.application_roadmaps?.length > 0 && (
              <div className="card mb-6">
                <h2 className="text-lg font-bold text-navy-900 mb-5">🗺️ Application Roadmaps</h2>
                {result.application_roadmaps.map((rm: any) => (
                  <div key={rm.scheme_id} className="mb-6 pb-6 border-b border-gray-100 last:border-0 last:pb-0 last:mb-0">
                    <h3 className="font-semibold text-navy-800 mb-3">{rm.scheme_name}</h3>
                    {rm.official_portal && (
                      <a href={rm.official_portal} target="_blank" rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-sm text-teal-600 hover:text-teal-700 font-medium mb-3">
                        <ExternalLink className="w-3.5 h-3.5" /> Official Portal
                      </a>
                    )}
                    <div className="space-y-2">
                      {rm.application_steps?.map((s: any) => (
                        <div
                          key={s.step_number}
                          onClick={() => toggleRoadmapStep(rm.scheme_id, s.step_number, !!s.is_completed)}
                          className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer transition-colors ${
                            s.is_completed ? 'bg-green-50 border border-green-200' : 'bg-gray-50 hover:bg-gray-100'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={!!s.is_completed}
                            onChange={() => {}}
                            className="mt-1 w-4 h-4 accent-teal-600"
                          />
                          <div className="flex-1">
                            <div className={`font-medium text-sm ${s.is_completed ? 'line-through text-gray-500' : 'text-gray-800'}`}>
                              Step {s.step_number}: {s.title}
                            </div>
                            <p className="text-xs text-gray-600">{s.description}</p>
                            {s.requires_official_visit && (
                              <span className="inline-flex items-center gap-1 mt-1 text-xs text-orange-600">
                                <MapPin className="w-3 h-3" /> In-person visit required
                              </span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
                <div className="mt-4 flex justify-end">
                  <button onClick={() => setActiveTab('verification')} className="btn-teal text-sm py-2">
                    Next: Source Verification →
                  </button>
                </div>
              </div>
            )}

            {/* Verification Result */}
            {activeTab === 'verification' && result.verification_result && (
              <div className="card mb-6">
                <h2 className="text-lg font-bold text-navy-900 mb-4">🛡️ Verification Report</h2>
                <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold mb-4 ${
                  result.verification_result.verification_status === 'VERIFIED' ? 'bg-green-100 text-green-800' :
                  result.verification_result.verification_status === 'VERIFIED_WITH_WARNINGS' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  <Shield className="w-4 h-4" />
                  {result.verification_result.verification_status?.replace(/_/g, ' ')}
                </div>
                {result.verification_result.source_warnings?.map((w: string, i: number) => (
                  <div key={i} className="flex items-start gap-2 p-2 bg-yellow-50 border-l-4 border-yellow-400 rounded-r-lg mb-2 text-xs text-yellow-800">
                    <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" /> {w}
                  </div>
                ))}
                {result.verification_result.reviewer_notes?.slice(0, 1).map((note: string, i: number) => (
                  <div key={i} className="p-3 bg-blue-50 rounded-lg text-xs text-blue-800 mt-2">{note}</div>
                ))}
                <div className="mt-4 flex justify-end">
                  <button onClick={() => setActiveTab('agents')} className="btn-secondary text-sm py-2">
                    View 6-Agent Execution Trace →
                  </button>
                </div>
              </div>
            )}

            {/* Reset */}
            <button onClick={() => { setResult(null); setOcrResult(null); }} className="btn-secondary">
              {t('workflow.reset')}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
