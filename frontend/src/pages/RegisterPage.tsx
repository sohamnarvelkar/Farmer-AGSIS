import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Shield, Eye, EyeOff, AlertCircle, CheckCircle, Zap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function RegisterPage() {
  const { register, loginDemo } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', password: '', fullName: '', confirm: '' });
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (form.password !== form.confirm) {
      setError('Passwords do not match');
      return;
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await register(form.email, form.password, form.fullName || undefined);
      navigate('/profile');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDemo = async () => {
    setLoading(true);
    try {
      await loginDemo();
      navigate('/demo');
    } catch {
      navigate('/demo');
    } finally {
      setLoading(false);
    }
  };

  const passwordStrength = form.password.length >= 12 ? 'strong' : form.password.length >= 8 ? 'medium' : 'weak';

  return (
    <div className="min-h-screen bg-gradient-to-br from-navy-800 to-teal-700 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6 sm:p-8">
        <div className="text-center mb-6 sm:mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 sm:w-16 sm:h-16 bg-navy-800 rounded-2xl mb-4">
            <Shield className="w-7 h-7 sm:w-8 sm:h-8 text-saffron-400" />
          </div>
          <h1 className="text-2xl font-bold text-navy-900">Create Account</h1>
          <p className="text-sm sm:text-base text-gray-500 mt-1">Join AGSIS to discover schemes for you</p>
        </div>

        <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl mb-6 text-blue-800 text-xs">
          <strong>Privacy:</strong> We collect only the minimum information needed to recommend schemes. 
          Your data is never sold or shared with third parties.
        </div>

        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-xl mb-4 text-red-700 text-sm">
            <AlertCircle className="w-4 h-4 flex-shrink-0" /> {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label">Full Name (Optional)</label>
            <input
              type="text"
              value={form.fullName}
              onChange={e => setForm({...form, fullName: e.target.value})}
              className="input"
              placeholder="Your name"
            />
          </div>
          <div>
            <label className="label">Email Address *</label>
            <input
              type="email"
              value={form.email}
              onChange={e => setForm({...form, email: e.target.value})}
              className="input"
              placeholder="you@example.com"
              required
            />
          </div>
          <div>
            <label className="label">Password *</label>
            <div className="relative">
              <input
                type={showPwd ? 'text' : 'password'}
                value={form.password}
                onChange={e => setForm({...form, password: e.target.value})}
                className="input pr-12"
                placeholder="At least 8 characters"
                required
              />
              <button type="button" onClick={() => setShowPwd(!showPwd)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            {form.password && (
              <div className="mt-1.5 flex items-center gap-2">
                <div className="flex-1 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                  <div className={`h-full rounded-full transition-all ${
                    passwordStrength === 'strong' ? 'w-full bg-green-500' :
                    passwordStrength === 'medium' ? 'w-2/3 bg-yellow-500' : 'w-1/3 bg-red-500'
                  }`} />
                </div>
                <span className="text-xs text-gray-500 capitalize">{passwordStrength}</span>
              </div>
            )}
          </div>
          <div>
            <label className="label">Confirm Password *</label>
            <div className="relative">
              <input
                type="password"
                value={form.confirm}
                onChange={e => setForm({...form, confirm: e.target.value})}
                className="input pr-12"
                placeholder="Repeat password"
                required
              />
              {form.confirm && form.password === form.confirm && (
                <CheckCircle className="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-green-500" />
              )}
            </div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full justify-center mt-2">
            {loading ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <div className="relative my-5">
          <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-gray-200" /></div>
          <div className="relative flex justify-center"><span className="bg-white px-4 text-sm text-gray-500">or</span></div>
        </div>

        <button onClick={handleDemo} disabled={loading} className="btn-teal w-full justify-center">
          <Zap className="w-4 h-4" /> Try Demo Mode (No Registration)
        </button>

        <p className="text-center text-sm text-gray-600 mt-5">
          Already have an account?{' '}
          <Link to="/login" className="text-navy-700 font-semibold hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
