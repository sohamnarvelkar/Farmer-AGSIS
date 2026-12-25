import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { 
  Send, Bot, User, Sparkles, Shield, AlertCircle, 
  RotateCcw, ExternalLink, Globe 
} from 'lucide-react';
import Navbar from '../components/Navbar';
import WorkflowStepper from '../components/WorkflowStepper';
import { useLang } from '../context/LangContext';
import { assistantAPI } from '../services/api';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
  suggested_schemes?: any[];
  timestamp?: string;
}

export default function AssistantPage() {
  const { t, language } = useLang();
  const getWelcomeMsg = (lang: string) =>
    lang === 'hi'
      ? 'नमस्ते किसान भाई/बहन! मैं KrishiSaarthi (Farmer AGSIS) AI सहायक हूँ। मैं आपको पीएम-किसान, फसल बीमा (PMFBY), किसान क्रेडिट कार्ड (KCC), सोलर पंप (PM-KUSUM), सिंचाई और कृषि यंत्र सब्सिडी योजनाओं की पात्रता, 7/12 या खसरा-खतौनी दस्तावेजों और आवेदन प्रक्रिया में मदद कर सकता हूँ। आप किस कृषि लाभ के बारे में जानना चाहते हैं?'
      : lang === 'mr'
      ? 'नमस्कार शेतकरी बंधू/भगिनींनो! मी KrishiSaarthi (Farmer AGSIS) AI सहाय्यक आहे. मी तुम्हाला पीएम-किसान, नमो शेतकरी, पीक विमा (PMFBY), किसान क्रेडिट कार्ड (KCC), सौर पंप (PM-KUSUM), ठिबक सिंचन व कृषी अवजारे अनुदान योजनांची पात्रता आणि ७/१२ कागदपत्रांबद्दल मार्गदर्शन करू शकतो. आपल्याला कोणत्या कृषी योजनेची माहिती हवी आहे?'
      : 'Hello! I am your KrishiSaarthi (Farmer AGSIS) AI Assistant. I can help you discover agricultural schemes (PM-KISAN, Namo Shetkari, PMFBY Crop Insurance, KCC, PM-KUSUM Solar Pumps, Micro-Irrigation, Tractor Subsidies), check your farm eligibility, prepare 7/12 & land documents, and guide you step-by-step. How can I help your farm today?';

  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: getWelcomeMsg(language),
    }
  ]);

  useEffect(() => {
    setMessages(prev => {
      if (prev.length === 1 && prev[0].role === 'assistant') {
        return [{ role: 'assistant', content: getWelcomeMsg(language) }];
      }
      return prev;
    });
  }, [language]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userText = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userText }]);
    setLoading(true);

    try {
      const res = await assistantAPI.chat(userText, language, sessionId || undefined);
      if (res.data.session_id && !sessionId) {
        setSessionId(res.data.session_id);
      }
      setMessages(prev => [
        ...prev, 
        { 
          role: 'assistant', 
          content: res.data.response,
          sources: res.data.sources,
          suggested_schemes: res.data.suggested_schemes,
        }
      ]);
    } catch (err: any) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'Sorry, I encountered an issue processing your query. Please verify the backend connection or try again.'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setSessionId('');
    setMessages([
      {
        role: 'assistant',
        content: getWelcomeMsg(language)
      }
    ]);
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar />

      <div className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-col">
        <WorkflowStepper profileComplete={true} />
        {/* Chat Header */}
        <div className="card p-4 sm:p-5 mb-4 flex flex-wrap items-center justify-between gap-3 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-600 flex items-center justify-center text-white shrink-0">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-bold text-navy-900 text-lg sm:text-xl flex flex-wrap items-center gap-2">
                <span>{t('assistant.title')}</span>
                <span className="badge-teal text-xs">Active</span>
              </h1>
              <p className="text-xs sm:text-sm text-gray-500">{t('assistant.subtitle')}</p>
            </div>
          </div>
          <button
            onClick={handleReset}
            className="flex items-center gap-1.5 px-3 py-2 text-xs sm:text-sm font-medium text-gray-600 hover:text-navy-900 hover:bg-gray-100 rounded-lg transition-colors whitespace-nowrap"
          >
            <RotateCcw className="w-3.5 h-3.5" /> {t('assistant.reset')}
          </button>
        </div>

        {/* Disclaimer Bar */}
        <div className="mb-4 px-3.5 py-2 bg-amber-50 border border-amber-200/80 rounded-xl flex items-center gap-2 text-xs text-amber-800">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-amber-600" />
          <span>
            <strong>Transparency Notice:</strong> All assistant explanations are based on published guidelines. AGSIS does not guarantee scheme approval.
          </span>
        </div>

        {/* Messages List */}
        <div className="card flex-1 overflow-y-auto p-4 sm:p-6 mb-4 space-y-4 h-[55vh] min-h-[360px] max-h-[620px]">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-navy-800 flex items-center justify-center text-white flex-shrink-0 mt-1">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-[82%] rounded-2xl p-4 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-navy-700 text-white rounded-br-none'
                    : 'bg-gray-100 text-gray-800 rounded-bl-none'
                }`}
              >
                <div className="whitespace-pre-wrap">{msg.content}</div>
                {msg.suggested_schemes && msg.suggested_schemes.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-gray-200 flex flex-wrap gap-1.5">
                    {msg.suggested_schemes.map((sc: any, i: number) => (
                      <Link
                        key={i}
                        to={`/schemes/${sc.id}`}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-teal-200 text-xs font-medium text-navy-900 hover:border-teal-500 transition-colors"
                      >
                        <span>{sc.scheme_name}</span>
                        {sc.eligibility_status && (
                          <span className="badge-teal text-[10px]">{sc.eligibility_status}</span>
                        )}
                      </Link>
                    ))}
                  </div>
                )}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-gray-200 text-xs text-gray-600">
                    <span className="font-semibold block mb-1">Citations & Official References:</span>
                    {msg.sources.map((s, i) => (
                      <div key={i} className="flex items-center gap-1 text-teal-700">
                        <ExternalLink className="w-3 h-3" />
                        <a href={s.url} target="_blank" rel="noreferrer" className="underline truncate">
                          {s.title || s.url}
                        </a>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-teal-600 flex items-center justify-center text-white flex-shrink-0 mt-1">
                  <User className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-3 justify-start items-center text-gray-500 text-sm py-2">
              <div className="w-8 h-8 rounded-full bg-navy-800 flex items-center justify-center text-white flex-shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="bg-gray-100 rounded-2xl px-4 py-2.5 text-xs text-gray-600 flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-teal-600 animate-pulse" />
                Consulting scheme knowledge base & analyzing guidelines...
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Quick Suggestion Pills */}
        <div className="flex flex-wrap gap-2 mb-3">
          {(language === 'hi'
            ? [
                'पीएम-किसान और नमो शेतकरी योजना में ₹12,000 कैसे मिलेंगे?',
                '3.5 एकड़ जमीन के लिए फसल बीमा (PMFBY) की पात्रता और प्रीमियम',
                'सोलर कृषि पंप (PM-KUSUM) और ठिबक सिंचन सब्सिडी की जानकारी',
                'किसान क्रेडिट कार्ड (KCC) 4% ब्याज दर पर लोन कैसे लें?',
              ]
            : language === 'mr'
            ? [
                'पीएम-किसान व नमो शेतकरी योजनेतून ₹12,000 कसे मिळतील?',
                '3.5 एकर शेतीसाठी पीक विमा (PMFBY) पात्रता व हप्ता',
                'सौर कृषी पंप (PM-KUSUM) आणि ठिबक सिंचन अनुदान माहिती',
                'किसान क्रेडिट कार्ड (KCC) 4% व्याजदराने कर्ज कसे मिळेल?',
              ]
            : [
                'How to get ₹12,000/yr under PM-KISAN & Namo Shetkari?',
                'Crop insurance (PMFBY) eligibility & premium for 3.5 acres',
                'PM-KUSUM solar pump & drip irrigation (PMKSY) subsidy details',
                'Kisan Credit Card (KCC) loan at 4% interest & required documents',
              ]
          ).map(suggestion => (
            <button
              key={suggestion}
              onClick={() => setInput(suggestion)}
              className="text-xs px-3 py-1.5 rounded-full bg-white border border-gray-200 text-gray-600 hover:border-navy-400 hover:text-navy-900 transition-colors"
            >
              {suggestion}
            </button>
          ))}
        </div>

        {/* Input Form */}
        <form onSubmit={handleSend} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder={t('assistant.placeholder')}
            className="input flex-1 py-3 text-sm"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="btn-primary px-5 py-3 rounded-xl disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">{t('assistant.send')}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
