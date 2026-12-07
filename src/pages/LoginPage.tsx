import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Lock, Mail, ArrowRight, Eye, EyeOff } from 'lucide-react';
import { AuthFrame } from '../components/auth/AuthFrame';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { success, error } = useToast();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!email.trim() || !password) {
      error('Authentication Error', 'Please provide email and password.');
      return;
    }
    setIsLoading(true);
    try {
      await login(email, password);
      success('Authentication Successful', 'Welcome to DataLeakGuard-CV.');
      navigate('/dashboard');
    } catch (err: any) {
      error('Login Failed', err?.message || 'Invalid credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthFrame>
      <section className="auth-card w-full max-w-md border bg-white p-7 sm:p-9" aria-labelledby="login-heading">
        <header className="mb-7">
          <h1 id="login-heading" className="text-[28px] font-semibold tracking-tight text-slate-950">Sign in</h1>
          <p className="mt-2 text-sm text-slate-600">Use your account credentials to continue.</p>
        </header>
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label htmlFor="login-email" className="mb-1.5 block text-sm font-medium text-slate-700">Email</label>
            <div className="auth-input-wrap">
              <Mail aria-hidden="true" />
              <input
                type="email"
                id="login-email"
                autoComplete="username"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="name@organization.com"
              />
            </div>
          </div>
          <div>
            <label htmlFor="login-password" className="mb-1.5 block text-sm font-medium text-slate-700">Password</label>
            <div className="auth-input-wrap">
              <Lock aria-hidden="true" />
              <input
                type={showPassword ? 'text' : 'password'}
                id="login-password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
              <button
                type="button"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="auth-password-toggle"
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
          </div>
          <button type="submit" disabled={isLoading} className="button-primary mt-2 w-full">
            <span>{isLoading ? 'Signing in…' : 'Sign in'}</span>
            {!isLoading && <ArrowRight size={17} aria-hidden="true" />}
          </button>
        </form>
        <div className="mt-7 border-t border-slate-100 pt-5 text-center">
          <p className="text-sm text-slate-600">
            New to DataLeakGuard?{' '}
            <Link to="/register" className="font-semibold text-indigo-700 hover:underline">Create an account</Link>
          </p>
        </div>
      </section>
    </AuthFrame>
  );
};
