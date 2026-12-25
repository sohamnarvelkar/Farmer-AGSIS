import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  ChevronRight, ChevronLeft, User, MapPin, Briefcase,
  GraduationCap, IndianRupee, Heart, Target, CheckCircle, AlertCircle
} from 'lucide-react';
import Navbar from '../components/Navbar';
import WorkflowStepper from '../components/WorkflowStepper';
import { useLang } from '../context/LangContext';
import { profileAPI } from '../services/api';

const STEPS = ['Consent', 'Location', 'Farmer Details', 'Farm & Land', 'Goals'];

const MAHARASHTRA_DISTRICTS = [
  'Pune', 'Nagpur', 'Mumbai City', 'Mumbai Suburban', 'Thane', 'Nashik', 
  'Chhatrapati Sambhajinagar (Aurangabad)', 'Kolhapur', 'Solapur', 'Amravati', 
  'Nanded', 'Jalgaon', 'Akola', 'Latur', 'Dhule', 'Ahmednagar', 'Satara', 
  'Sangli', 'Chandrapur', 'Parbhani', 'Yavatmal', 'Jalna', 'Buldhana', 
  'Beed', 'Gondia', 'Wardha', 'Osmanabad (Dharashiv)', 'Bhandara', 'Washim', 
  'Hingoli', 'Gadchiroli', 'Palghar', 'Ratnagiri', 'Sindhudurg', 'Raigad', 'Nandurbar'
];

const FARMER_ROLES = [
  { value: 'farmer', label: 'Cultivator / Farmer' },
  { value: 'marginal_farmer', label: 'Marginal Farmer (< 2.5 acres / 1 ha)' },
  { value: 'small_farmer', label: 'Small Farmer (2.5 – 5 acres / 1–2 ha)' },
  { value: 'tenant_farmer', label: 'Tenant Farmer / Sharecropper' },
  { value: 'horticulture_farmer', label: 'Horticulture / Fruit & Vegetable Farmer' },
  { value: 'dairy_livestock_farmer', label: 'Dairy / Livestock Farmer' },
  { value: 'fisheries_farmer', label: 'Fisheries / Aquaculture Farmer' },
  { value: 'agricultural_labourer', label: 'Agricultural Labourer' },
  { value: 'fpo_member', label: 'FPO / Farmer Cooperative Member' },
];

const LAND_OWNERSHIP_TYPES = [
  { value: 'owned', label: 'Owned Land (7/12 / Khasra in my name)' },
  { value: 'joint_family', label: 'Joint Family Land' },
  { value: 'leased_tenant', label: 'Leased / Tenant Cultivation' },
  { value: 'sharecropper', label: 'Sharecropper (Bataidar)' },
  { value: 'landless', label: 'Landless Agricultural Worker' },
];

const IRRIGATION_SOURCES = [
  { value: 'rainfed', label: 'Rainfed (Monsoon Dependent)' },
  { value: 'borewell_tubewell', label: 'Borewell / Tubewell / Dug Well' },
  { value: 'canal', label: 'Canal / Dam Irrigation' },
  { value: 'drip_sprinkler', label: 'Drip / Sprinkler Micro-Irrigation' },
  { value: 'pond_tank', label: 'Farm Pond / Tank' },
  { value: 'none', label: 'No Irrigation Source' },
];

const INCOME_RANGES = [
  { value: 'below_50k', label: 'Below ₹50,000/year' },
  { value: '50k_1l', label: '₹50,000 – ₹1,00,000' },
  { value: '1l_1.5l', label: '₹1,00,000 – ₹1,50,000' },
  { value: '1.5l_2.5l', label: '₹1,50,000 – ₹2,50,000' },
  { value: '2.5l_5l', label: '₹2,50,000 – ₹5,00,000' },
  { value: '5l_10l', label: '₹5,00,000 – ₹10,00,000' },
  { value: 'above_10l', label: 'Above ₹10,00,000' },
];

export default function ProfilePage() {
  const { t } = useLang();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  const [form, setForm] = useState({
    consent_given: false,
    state: 'maharashtra',
    district: '',
    age: '',
    gender: '',
    caste_category: '',
    occupation: 'farmer',
    income_range: '',
    land_holding_acres: '',
    land_ownership_type: 'owned',
    primary_crops: '',
    irrigation_source: '',
    has_kcc: '',
    has_pm_kisan_registration: '',
    bank_account_aadhaar_seeded: '',
    is_bpl: '',
    is_differently_abled: '',
    family_size: '',
    primary_goal: '',
  });

  const set = (field: string, value: any) => setForm(f => ({ ...f, [field]: value }));

  useEffect(() => {
    profileAPI.get().then(res => {
      const p = res.data;
      if (p) {
        setForm({
          consent_given: !!p.consent_given,
          state: p.state || 'maharashtra',
          district: p.district || '',
          age: p.age ? String(p.age) : '',
          gender: p.gender || '',
          caste_category: p.caste_category || '',
          occupation: p.occupation || 'farmer',
          income_range: p.income_range || '',
          land_holding_acres: p.land_holding_acres !== undefined && p.land_holding_acres !== null ? String(p.land_holding_acres) : '',
          land_ownership_type: p.land_ownership_type || 'owned',
          primary_crops: Array.isArray(p.primary_crops) ? p.primary_crops.join(', ') : (p.primary_crops || ''),
          irrigation_source: p.irrigation_source || '',
          has_kcc: p.has_kcc === true ? 'yes' : p.has_kcc === false ? 'no' : '',
          has_pm_kisan_registration: p.has_pm_kisan_registration === true ? 'yes' : p.has_pm_kisan_registration === false ? 'no' : '',
          bank_account_aadhaar_seeded: p.bank_account_aadhaar_seeded === true ? 'yes' : p.bank_account_aadhaar_seeded === false ? 'no' : '',
          is_bpl: p.is_bpl === true ? 'yes' : p.is_bpl === false ? 'no' : '',
          is_differently_abled: p.is_differently_abled === true ? 'yes' : p.is_differently_abled === false ? 'no' : '',
          family_size: p.family_size ? String(p.family_size) : '',
          primary_goal: p.primary_goal || '',
        });
      }
    }).catch(() => {});
  }, []);

  const handleSubmit = async () => {
    setLoading(true);
    setError('');
    try {
      const cropsList = form.primary_crops
        ? form.primary_crops.split(',').map(c => c.trim().toLowerCase()).filter(Boolean)
        : undefined;
      const payload = {
        ...form,
        consent_given: form.consent_given,
        age: form.age ? parseInt(form.age) : undefined,
        land_holding_acres: form.land_holding_acres !== '' ? parseFloat(form.land_holding_acres) : undefined,
        primary_crops: cropsList,
        has_kcc: form.has_kcc === 'yes' ? true : form.has_kcc === 'no' ? false : undefined,
        has_pm_kisan_registration: form.has_pm_kisan_registration === 'yes' ? true : form.has_pm_kisan_registration === 'no' ? false : undefined,
        bank_account_aadhaar_seeded: form.bank_account_aadhaar_seeded === 'yes' ? true : form.bank_account_aadhaar_seeded === 'no' ? false : undefined,
        is_bpl: form.is_bpl === 'yes' ? true : form.is_bpl === 'no' ? false : undefined,
        is_differently_abled: form.is_differently_abled === 'yes' ? true : form.is_differently_abled === 'no' ? false : undefined,
        family_size: form.family_size ? parseInt(form.family_size) : undefined,
      };
      await profileAPI.create(payload).catch(() => profileAPI.update(payload));
      setSaved(true);
      setTimeout(() => navigate('/workflow'), 1500);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to save profile');
    } finally {
      setLoading(false);
    }
  };

  const stepContent = [
    // Step 0: Consent
    <div key="consent" className="space-y-4">
      <div className="p-5 bg-blue-50 border border-blue-200 rounded-xl">
        <h3 className="font-bold text-blue-900 mb-3 flex items-center gap-2">
          <Heart className="w-5 h-5" /> Why we collect this information
        </h3>
        <ul className="text-blue-800 text-sm space-y-2">
          <li>• We collect only information needed to match you with relevant government schemes</li>
          <li>• Your data is processed locally and not shared with third parties</li>
          <li>• You can update or delete your profile at any time</li>
          <li>• We do not ask for Aadhaar numbers, bank details or other sensitive identifiers</li>
          <li>• This platform is not affiliated with any government authority</li>
        </ul>
      </div>
      <label className="flex items-start gap-3 p-4 border-2 border-gray-200 rounded-xl cursor-pointer hover:border-navy-400 transition-colors">
        <input
          type="checkbox"
          checked={form.consent_given}
          onChange={e => set('consent_given', e.target.checked)}
          className="mt-1 w-5 h-5 accent-navy-700"
        />
        <span className="text-sm text-gray-700">{t('profile.consent')}</span>
      </label>
    </div>,

    // Step 1: Location
    <div key="location" className="space-y-4">
      <div>
        <label className="label">{t('profile.state')} *</label>
        <select value={form.state || 'maharashtra'} onChange={e => set('state', e.target.value)} className="input">
          <option value="maharashtra">Maharashtra (महाराष्ट्र)</option>
        </select>
        <p className="text-xs text-teal-700 mt-1">✓ AGSIS is dedicated to Maharashtra state schemes and central welfare programmes.</p>
      </div>
      <div>
        <label className="label">{t('profile.district')} *</label>
        <select value={form.district} onChange={e => set('district', e.target.value)} className="input">
          <option value="">Select your district in Maharashtra</option>
          {MAHARASHTRA_DISTRICTS.map(d => (
            <option key={d} value={d.toLowerCase().split(' ')[0]}>{d}</option>
          ))}
        </select>
        <p className="text-xs text-gray-400 mt-1">District determines eligibility for local schemes and zilla parishad programs</p>
      </div>
    </div>,

    // Step 2: Demographics
    <div key="demographics" className="space-y-4">
      <div>
        <label className="label">{t('profile.age')} *</label>
        <input type="number" value={form.age} onChange={e => set('age', e.target.value)}
          min="1" max="120" className="input" placeholder="Enter your age" />
      </div>
      <div>
        <label className="label">{t('profile.gender')}</label>
        <select value={form.gender} onChange={e => set('gender', e.target.value)} className="input">
          <option value="">Prefer not to say</option>
          <option value="male">Male / पुरुष</option>
          <option value="female">Female / महिला</option>
          <option value="other">Other / अन्य</option>
        </select>
      </div>
      <div>
        <label className="label">Caste Category</label>
        <select value={form.caste_category} onChange={e => set('caste_category', e.target.value)} className="input">
          <option value="">Prefer not to specify</option>
          <option value="SC">SC (Scheduled Caste)</option>
          <option value="ST">ST (Scheduled Tribe)</option>
          <option value="OBC">OBC (Other Backward Class)</option>
          <option value="EWS">EWS (Economically Weaker Section)</option>
          <option value="EBC">EBC (Economically Backward Class)</option>
          <option value="GENERAL">General</option>
        </select>
        <p className="text-xs text-gray-400 mt-1">Required only for category-specific scheme eligibility. This is optional.</p>
      </div>
    </div>,

    // Step 3: Farm & Land Details
    <div key="farm" className="space-y-4">
      <div>
        <label className="label">{t('profile.occupation')} *</label>
        <select value={form.occupation} onChange={e => set('occupation', e.target.value)} className="input">
          {FARMER_ROLES.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="label">Land Holding (in Acres)</label>
          <input type="number" step="0.1" min="0" value={form.land_holding_acres}
            onChange={e => set('land_holding_acres', e.target.value)}
            className="input" placeholder="e.g., 3.5" />
          <p className="text-xs text-gray-400 mt-1">1 Hectare ≈ 2.47 Acres. Enter 0 if landless.</p>
        </div>
        <div>
          <label className="label">Land Ownership Type</label>
          <select value={form.land_ownership_type} onChange={e => set('land_ownership_type', e.target.value)} className="input">
            {LAND_OWNERSHIP_TYPES.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
          </select>
        </div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="label">Primary Crops Grown</label>
          <input type="text" value={form.primary_crops} onChange={e => set('primary_crops', e.target.value)}
            className="input" placeholder="e.g., Rice, Wheat, Cotton, Soybean" />
        </div>
        <div>
          <label className="label">Irrigation Source</label>
          <select value={form.irrigation_source} onChange={e => set('irrigation_source', e.target.value)} className="input">
            <option value="">Select irrigation source</option>
            {IRRIGATION_SOURCES.map(i => <option key={i.value} value={i.value}>{i.label}</option>)}
          </select>
        </div>
      </div>
      <div>
        <label className="label">{t('profile.income')}</label>
        <select value={form.income_range} onChange={e => set('income_range', e.target.value)} className="input">
          <option value="">Select annual farm/household income</option>
          {INCOME_RANGES.map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="label">Do you have a Kisan Credit Card (KCC)?</label>
          <select value={form.has_kcc} onChange={e => set('has_kcc', e.target.value)} className="input">
            <option value="">Select</option>
            <option value="yes">Yes</option>
            <option value="no">No</option>
          </select>
        </div>
        <div>
          <label className="label">Registered under PM-KISAN?</label>
          <select value={form.has_pm_kisan_registration} onChange={e => set('has_pm_kisan_registration', e.target.value)} className="input">
            <option value="">Select</option>
            <option value="yes">Yes</option>
            <option value="no">No</option>
          </select>
        </div>
      </div>
    </div>,

    // Step 4: Goals
    <div key="goals" className="space-y-4">
      <div>
        <label className="label">{t('profile.goal')}</label>
        <textarea value={form.primary_goal} onChange={e => set('primary_goal', e.target.value)}
          className="input min-h-[100px] resize-none"
          placeholder="e.g., Looking for PM-KISAN, crop insurance (PMFBY), solar pump subsidy (PM-KUSUM), drip irrigation, or KCC loan..." />
        <p className="text-xs text-gray-400 mt-1">Be specific about crops, irrigation, or machinery needs for better matches</p>
      </div>
      <div>
        <label className="label">Family Size</label>
        <input type="number" value={form.family_size} onChange={e => set('family_size', e.target.value)}
          min="1" max="20" className="input" placeholder="Total family members" />
      </div>
      <div>
        <label className="label">Do you have any disability?</label>
        <select value={form.is_differently_abled} onChange={e => set('is_differently_abled', e.target.value)} className="input">
          <option value="">Prefer not to say</option>
          <option value="yes">Yes — I am a Divyangjan</option>
          <option value="no">No</option>
        </select>
      </div>
    </div>,
  ];

  const canNext = () => {
    if (step === 0) return form.consent_given;
    if (step === 1) return !!form.state;
    if (step === 2) return !!form.age;
    if (step === 3) return !!form.occupation;
    return true;
  };

  if (saved) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold text-navy-900">Profile Saved!</h2>
          <p className="text-gray-500 mt-2">Starting AI workflow...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        <WorkflowStepper profileComplete={!!form.state && !!form.age && !!form.occupation} />
        <div className="max-w-2xl mx-auto">
        <div className="text-center mb-6 sm:mb-8">
          <h1 className="page-title">{t('profile.title')}</h1>
          <p className="page-subtitle">{t('profile.subtitle')}</p>
        </div>

        {/* Progress */}
        <div className="flex items-center gap-2 mb-8">
          {STEPS.map((s, i) => (
            <React.Fragment key={s}>
              <div className={`flex items-center gap-2 ${i <= step ? 'text-navy-700' : 'text-gray-400'}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-all ${
                  i < step ? 'bg-teal-500 text-white' :
                  i === step ? 'bg-navy-700 text-white' :
                  'bg-gray-100 text-gray-400'
                }`}>
                  {i < step ? '✓' : i + 1}
                </div>
                <span className="hidden sm:inline text-xs font-medium">{s}</span>
              </div>
              {i < STEPS.length - 1 && <div className={`flex-1 h-0.5 ${i < step ? 'bg-teal-500' : 'bg-gray-200'}`} />}
            </React.Fragment>
          ))}
        </div>

        {/* Content */}
        <div className="card mb-6">
          <h2 className="text-lg font-bold text-navy-900 mb-5 flex items-center gap-2">
            {step === 0 && <><Heart className="w-5 h-5 text-blue-500" /> Consent & Privacy</>}
            {step === 1 && <><MapPin className="w-5 h-5 text-green-500" /> Your Location</>}
            {step === 2 && <><User className="w-5 h-5 text-purple-500" /> Personal Details</>}
            {step === 3 && <><IndianRupee className="w-5 h-5 text-orange-500" /> Socioeconomic Profile</>}
            {step === 4 && <><Target className="w-5 h-5 text-red-500" /> Your Goals</>}
          </h2>
          {stepContent[step]}
        </div>

        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-xl mb-4 text-red-700 text-sm">
            <AlertCircle className="w-4 h-4 flex-shrink-0" /> {error}
          </div>
        )}

        {/* Navigation */}
        <div className="flex gap-3">
          {step > 0 && (
            <button onClick={() => setStep(s => s - 1)} className="btn-secondary flex-1 justify-center">
              <ChevronLeft className="w-4 h-4" /> {t('common.previous')}
            </button>
          )}
          {step < STEPS.length - 1 ? (
            <button
              onClick={() => setStep(s => s + 1)}
              disabled={!canNext()}
              className="btn-primary flex-1 justify-center"
            >
              {t('common.next')} <ChevronRight className="w-4 h-4" />
            </button>
          ) : (
            <button onClick={handleSubmit} disabled={loading || !canNext()} className="btn-teal flex-1 justify-center">
              {loading ? 'Saving...' : 'Save Profile & Find Schemes'}
            </button>
          )}
        </div>
        </div>
      </div>
    </div>
  );
}
