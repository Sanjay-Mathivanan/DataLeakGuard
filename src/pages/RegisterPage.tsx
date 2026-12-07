import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, Lock, Mail, User } from 'lucide-react';
import { AuthFrame } from '../components/auth/AuthFrame';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const { register } = useAuth();
  const { success, error } = useToast();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const calculateStrength = (value: string) =>
    Number(value.length >= 8) + Number(/[A-Z]/.test(value)) + Number(/[0-9]/.test(value)) + Number(/[^A-Za-z0-9]/.test(value));
  const strength = calculateStrength(password);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!fullName.trim()) return error('Validation Error', 'Please enter your full name.');
    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return error('Validation Error', 'Please enter a valid email address.');
    if (!password || password.length < 12) return error('Validation Error', 'Password must be at least 12 characters long.');
    if (password !== confirmPassword) return error('Password Mismatch', 'Passwords do not match.');
    if (!agreeTerms) return error('Terms Required', 'Please accept the Terms & Conditions.');
    setIsLoading(true);
    try {
      await register(fullName, email, password);
      success('Registration Successful', 'Your account has been created.');
      navigate('/dashboard');
    } catch (err: any) {
      error('Registration Failed', err?.message || 'An error occurred during account registration.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthFrame>
      <section className="auth-card w-full max-w-md border bg-white p-6 sm:p-8" aria-labelledby="register-heading">
        <header className="mb-6">
          <h1 id="register-heading" className="text-[27px] font-semibold tracking-tight text-slate-950">Create your account</h1>
          <p className="mt-2 text-sm text-slate-600">Set up your DataLeakGuard workspace.</p>
        </header>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="register-name" className="mb-1.5 block text-sm font-medium text-slate-700">Full name</label>
            <div className="auth-input-wrap">
              <User aria-hidden="true" />
              <input id="register-name" type="text" autoComplete="name" required value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="Your name" />
            </div>
          </div>
          <div>
            <label htmlFor="register-email" className="mb-1.5 block text-sm font-medium text-slate-700">Email</label>
            <div className="auth-input-wrap">
              <Mail aria-hidden="true" />
              <input id="register-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@organization.com" />
            </div>
          </div>
          <div>
            <label htmlFor="register-password" className="mb-1.5 block text-sm font-medium text-slate-700">Password</label>
            <div className="auth-input-wrap">
              <Lock aria-hidden="true" />
              <input id="register-password" type={showPassword ? 'text' : 'password'} autoComplete="new-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
              <button type="button" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? 'Hide password' : 'Show password'} className="auth-password-toggle">
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
            <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
              <span>At least 12 characters</span>
              {password && <span>Password strength: {strength <= 1 ? 'Low' : strength <= 3 ? 'Moderate' : 'Strong'}</span>}
            </div>
            {password && <div className="auth-strength" aria-label={`Password strength criteria ${strength} of 4`}>
              {[1, 2, 3, 4].map((step) => <span key={step} className={step <= strength ? 'is-filled' : ''} />)}
            </div>}
          </div>
          <div>
            <label htmlFor="register-confirm-password" className="mb-1.5 block text-sm font-medium text-slate-700">Confirm password</label>
            <div className="auth-input-wrap">
              <Lock aria-hidden="true" />
              <input id="register-confirm-password" type={showConfirmPassword ? 'text' : 'password'} autoComplete="new-password" required value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
              <button type="button" onClick={() => setShowConfirmPassword((visible) => !visible)} aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'} className="auth-password-toggle">
                {showConfirmPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
          </div>
          <label htmlFor="terms" className="flex items-start gap-2.5 text-xs leading-relaxed text-slate-600">
            <input id="terms" type="checkbox" required checked={agreeTerms} onChange={(event) => setAgreeTerms(event.target.checked)} className="mt-0.5 h-4 w-4 accent-indigo-700" />
            <span>I agree to the Terms &amp; Conditions and understand that DataLeakGuard-CV provides project-defined integrity assurance diagnostics.</span>
          </label>
          <button type="submit" disabled={isLoading} className="button-primary mt-1 w-full">
            <span>{isLoading ? 'Creating account…' : 'Create account'}</span>
            {!isLoading && <ArrowRight size={17} aria-hidden="true" />}
          </button>
        </form>
        <div className="mt-5 border-t border-slate-100 pt-4 text-center">
          <p className="text-sm text-slate-600">Already have an account? <Link to="/login" className="font-semibold text-indigo-700 hover:underline">Sign in</Link></p>
        </div>
      </section>
    </AuthFrame>
  );
};
