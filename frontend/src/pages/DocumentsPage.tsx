import React, { useEffect, useState } from 'react';
import {
  FileText, Upload, CheckCircle, AlertTriangle, Trash2,
  Eye, ShieldAlert, Loader, Check
} from 'lucide-react';
import Navbar from '../components/Navbar';
import WorkflowStepper from '../components/WorkflowStepper';
import { useLang } from '../context/LangContext';
import { schemesAPI, documentsAPI } from '../services/api';

const STATUS_BADGE: Record<string, { cls: string; label: string }> = {
  not_provided: { cls: 'badge-gray', label: 'Not provided' },
  uploaded: { cls: 'badge-yellow', label: 'Uploaded - review needed' },
  text_extracted: { cls: 'badge-blue', label: 'Text extracted - confirmation required' },
  confirmed: { cls: 'badge-green', label: 'Confirmed by user' },
};

export default function DocumentsPage() {
  const { t } = useLang();
  const [schemes, setSchemes] = useState<any[]>([]);
  const [selectedSchemeId, setSelectedSchemeId] = useState('');
  const [checklist, setChecklist] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [uploadingDoc, setUploadingDoc] = useState<string | null>(null);
  const [previewUrls, setPreviewUrls] = useState<Record<string, { url: string; type: string }>>({});
  const [activeDoc, setActiveDoc] = useState<any>(null);
  const [editedFields, setEditedFields] = useState<Record<string, string>>({});
  const [error, setError] = useState('');

  useEffect(() => {
    const init = async () => {
      try {
        const res = await schemesAPI.list({ per_page: 50 });
        const items = res.data.items || [];
        setSchemes(items);
        if (items.length > 0) {
          setSelectedSchemeId(items[0].id);
        }
      } catch {
        setError('Failed to load schemes');
      } finally {
        setLoading(false);
      }
    };
    init();
  }, []);

  const loadChecklist = async (schemeId: string) => {
    if (!schemeId) return;
    setError('');
    try {
      const res = await documentsAPI.checklist(schemeId);
      setChecklist(res.data);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to load checklist');
    }
  };

  useEffect(() => {
    if (selectedSchemeId) {
      loadChecklist(selectedSchemeId);
    }
  }, [selectedSchemeId]);

  const handleUpload = async (docName: string, file: File | undefined) => {
    if (!file || !selectedSchemeId) return;
    setUploadingDoc(docName);
    setError('');
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrls(prev => ({ ...prev, [docName]: { url: objectUrl, type: file.type } }));

    try {
      const res = await documentsAPI.analyze(file, selectedSchemeId, docName);
      setActiveDoc({ ...res.data, docName });
      const initialFields: Record<string, string> = {};
      Object.entries(res.data.extracted_fields || {}).forEach(([k, v]) => {
        initialFields[k] = String(v ?? '');
      });
      setEditedFields(initialFields);
      await loadChecklist(selectedSchemeId);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Document analysis failed');
    } finally {
      setUploadingDoc(null);
    }
  };

  const handleConfirm = async (documentId: string) => {
    setError('');
    try {
      await documentsAPI.confirm(documentId, editedFields);
      setActiveDoc(null);
      await loadChecklist(selectedSchemeId);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Confirmation failed');
    }
  };

  const handleRemove = async (documentId: string, docName: string) => {
    setError('');
    try {
      await documentsAPI.remove(documentId);
      if (activeDoc?.document_id === documentId) setActiveDoc(null);
      setPreviewUrls(prev => {
        const copy = { ...prev };
        delete copy[docName];
        return copy;
      });
      await loadChecklist(selectedSchemeId);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Delete failed');
    }
  };

  const allDocs = [
    ...(checklist?.required_documents || []),
    ...(checklist?.optional_documents || []),
  ];

  return (
    <div className="min-h-screen bg-gray-50 pb-16">
      <Navbar />
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        <WorkflowStepper profileComplete={true} />
        <div className="mb-6">
          <h1 className="page-title flex items-center gap-3">
            <FileText className="w-7 h-7 sm:w-8 sm:h-8 text-teal-600 shrink-0" />
            <span>{t('doc.title')}</span>
          </h1>
          <p className="page-subtitle">
            {t('doc.subtitle')}
          </p>
        </div>

        {/* Non-authentication Legal Disclaimer */}
        <div className="mb-6 p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-start gap-3 text-xs sm:text-sm text-amber-900">
          <ShieldAlert className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <strong>Important Legal Notice:</strong> OCR text extraction is provided solely to help you check readability and pre-fill review checklists.
            AGSIS <strong>does not authenticate documents, verify their genuineness, or establish their legal validity</strong>.
            Uploaded files are deleted immediately after OCR processing.
          </div>
        </div>

        {/* Scheme Selector */}
        <div className="card mb-6">
          <label className="label">{t('doc.select_scheme')}</label>
          <select
            value={selectedSchemeId}
            onChange={e => { setSelectedSchemeId(e.target.value); setActiveDoc(null); }}
            className="input text-sm"
            disabled={loading}
          >
            {schemes.map(s => (
              <option key={s.id} value={s.id}>{s.scheme_name}</option>
            ))}
          </select>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" /> {error}
          </div>
        )}

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Checklist */}
          <div className="space-y-3">
            <h2 className="text-lg font-bold text-navy-900">
              Checklist ({allDocs.filter(d => d.status === 'confirmed').length}/{allDocs.length} Confirmed)
            </h2>
            {allDocs.map((item: any) => {
              const badge = STATUS_BADGE[item.status] || STATUS_BADGE.not_provided;
              const isUploading = uploadingDoc === item.document_name;
              return (
                <div key={item.document_name} className="card p-4 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-semibold text-sm text-navy-900 flex items-center gap-2">
                        {item.document_name}
                        <span className={item.is_mandatory ? 'badge-red text-[10px]' : 'badge-gray text-[10px]'}>
                          {item.is_mandatory ? 'Required' : 'Optional'}
                        </span>
                      </div>
                      {item.description && <p className="text-xs text-gray-500 mt-0.5">{item.description}</p>}
                    </div>
                    <span className={badge.cls}>{badge.label}</span>
                  </div>

                  {item.ocr_confidence !== null && item.ocr_confidence !== undefined && (
                    <div className="text-xs text-gray-600">
                      OCR Confidence: <strong>{item.ocr_confidence}%</strong>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-2">
                    <label className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-navy-50 hover:bg-navy-100 text-navy-700 rounded-lg text-xs font-semibold cursor-pointer">
                      {isUploading ? <Loader className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
                      {isUploading ? 'Running OCR...' : t('doc.upload')}
                      <input
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png"
                        className="hidden"
                        disabled={isUploading}
                        onChange={e => handleUpload(item.document_name, e.target.files?.[0])}
                      />
                    </label>

                    {item.document_id && (
                      <>
                        <button
                          onClick={() => {
                            setActiveDoc({
                              document_id: item.document_id,
                              docName: item.document_name,
                              status: item.status,
                              ocr_confidence: item.ocr_confidence,
                              extracted_text: item.extracted_text,
                              extracted_fields: item.extracted_fields || {},
                              warnings: [],
                            });
                            const f: Record<string, string> = {};
                            Object.entries(item.confirmed_fields || item.extracted_fields || {}).forEach(([k, v]) => {
                              f[k] = String(v ?? '');
                            });
                            setEditedFields(f);
                          }}
                          className="inline-flex items-center gap-1 px-3 py-1.5 border border-gray-200 rounded-lg text-xs font-medium text-gray-700 hover:bg-gray-50"
                        >
                          <Eye className="w-3.5 h-3.5" /> Inspect &amp; Confirm
                        </button>
                        <button
                          onClick={() => handleRemove(item.document_id, item.document_name)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 border border-red-200 rounded-lg text-xs font-medium text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="w-3.5 h-3.5" /> Remove
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Inspector & Confirmation Panel */}
          <div>
            {activeDoc ? (
              <div className="card sticky top-20 space-y-4">
                <div className="flex items-center justify-between border-b border-gray-100 pb-3">
                  <div>
                    <h3 className="font-bold text-navy-900 text-base">{activeDoc.docName}</h3>
                    <p className="text-xs text-gray-500">Document ID: {activeDoc.document_id.slice(0, 8)}...</p>
                  </div>
                  {activeDoc.ocr_confidence !== null && activeDoc.ocr_confidence !== undefined && (
                    <span className={activeDoc.ocr_confidence >= 60 ? 'badge-green' : 'badge-yellow'}>
                      Confidence: {activeDoc.ocr_confidence}%
                    </span>
                  )}
                </div>

                {activeDoc.warnings?.map((w: string, i: number) => (
                  <div key={i} className="p-2.5 bg-yellow-50 border-l-4 border-yellow-400 text-xs text-yellow-800 rounded-r-lg">
                    {w}
                  </div>
                ))}

                {/* Original Document Preview */}
                {previewUrls[activeDoc.docName] && (
                  <div>
                    <div className="text-xs font-semibold text-gray-600 mb-1">Original Document Preview</div>
                    {previewUrls[activeDoc.docName].type === 'application/pdf' ? (
                      <iframe src={previewUrls[activeDoc.docName].url} title="PDF Preview" className="w-full h-48 rounded-lg border border-gray-200" />
                    ) : (
                      <img src={previewUrls[activeDoc.docName].url} alt="Document preview" className="max-h-48 rounded-lg border border-gray-200 object-contain" />
                    )}
                  </div>
                )}

                {/* Extracted Text Preview */}
                <div>
                  <div className="text-xs font-semibold text-gray-600 mb-1">Extracted OCR Text</div>
                  <pre className="p-3 bg-gray-50 border border-gray-200 rounded-xl text-xs text-gray-700 whitespace-pre-wrap max-h-40 overflow-y-auto">
                    {activeDoc.extracted_text || 'No readable text extracted.'}
                  </pre>
                </div>

                {/* Recognized Fields + Citizen Confirmation */}
                <div>
                  <div className="text-xs font-semibold text-gray-600 mb-2">
                    Recognized Fields (Please review &amp; edit before confirming)
                  </div>
                  {Object.keys(editedFields).length === 0 ? (
                    <p className="text-xs text-gray-500 italic">No structured fields detected automatically; review the extracted text above.</p>
                  ) : (
                    <div className="space-y-2">
                      {Object.entries(editedFields).map(([k, v]) => (
                        <div key={k} className="flex items-center gap-2">
                          <span className="text-xs text-gray-500 w-36 truncate">{k}</span>
                          <input
                            value={v}
                            onChange={e => setEditedFields(prev => ({ ...prev, [k]: e.target.value }))}
                            className="input py-1.5 text-xs flex-1"
                          />
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex gap-2 pt-2">
                  <button
                    onClick={() => handleConfirm(activeDoc.document_id)}
                    className="btn-teal flex-1 justify-center text-sm py-2.5"
                  >
                    <Check className="w-4 h-4" /> Confirm Extracted Details
                  </button>
                </div>
              </div>
            ) : (
              <div className="card text-center py-12 text-gray-400">
                <Upload className="w-10 h-10 mx-auto mb-3 opacity-50" />
                <p className="text-sm font-medium text-gray-600">Select or upload a document from the checklist</p>
                <p className="text-xs mt-1">Supports PDF, JPG, JPEG, and PNG up to 10MB</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
