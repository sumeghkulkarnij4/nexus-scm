import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { ShieldCheck, ArrowRight, Lock, Mail, User, Eye, EyeOff } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { Badge, Button, useToast } from '@/components/ui/Primitives';

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const { toast } = useToast();

  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('admin@nexus-scm.in');
  const [password, setPassword] = useState('NexusDemo@2026');
  const [showPassword, setShowPassword] = useState(false);
  const [fullName, setFullName] = useState('');
  const [jobTitle, setJobTitle] = useState('Supply Chain Analyst');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        toast('Signed in to NEXUS SCM', 'success');
      } else {
        await register({ email, full_name: fullName, password, job_title: jobTitle });
        toast('Account created and signed in', 'success');
      }
    } catch (err: any) {
      setError(err?.message || 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const quickFill = (roleEmail: string) => {
    setMode('login');
    setEmail(roleEmail);
    setPassword('NexusDemo@2026');
    setError('');
  };

  return (
    <div
      className="flex min-h-screen items-center justify-center bg-[#0B1220] px-4 py-10 text-slate-100"
      style={{
        backgroundImage: 'radial-gradient(#1e293b 1px, transparent 1px)',
        backgroundSize: '24px 24px',
      }}
    >
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="grid w-full max-w-4xl grid-cols-1 overflow-hidden rounded-lg border border-[#263449] bg-[#101A2B] shadow-2xl md:grid-cols-5"
      >
        {/* Left enterprise overview panel */}
        <div className="flex flex-col justify-between border-b border-[#263449] bg-[#0F172A] p-7 md:col-span-2 md:border-b-0 md:border-r">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-md bg-blue-600 text-xs font-bold text-white">
                NX
              </div>
              <div>
                <div className="text-sm font-semibold tracking-wide text-slate-100">NEXUS SCM</div>
                <div className="text-[11px] text-slate-400">Intelligent Supply Chain OS</div>
              </div>
            </div>

            <h1 className="mt-7 text-[17px] font-semibold leading-snug tracking-tight text-slate-100">
              Enterprise demand planning, inventory math, and route optimization.
            </h1>
            <p className="mt-2.5 text-xs leading-relaxed text-slate-400">
              Unified operational intelligence powered by chronological ML forecasting, EOQ/ROP inventory policies, and OR-Tools logistics routing.
            </p>
          </div>

          <div className="mt-8 space-y-2 rounded-md border border-[#263449] bg-[#151F30] p-3.5">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-teal-400">
                <ShieldCheck className="h-3.5 w-3.5" />
                Demo Accounts
              </span>
              <span className="text-[10px] text-slate-400">Click to fill</span>
            </div>
            <div className="space-y-1 pt-1 text-[11px] text-slate-300">
              {[
                { mail: 'admin@nexus-scm.in', role: 'Admin' },
                { mail: 'manager@nexus-scm.in', role: 'Manager' },
                { mail: 'analyst@nexus-scm.in', role: 'Analyst' },
              ].map((acc) => (
                <button
                  key={acc.mail}
                  type="button"
                  onClick={() => quickFill(acc.mail)}
                  className={`flex w-full items-center justify-between rounded px-2 py-1.5 transition-colors ${
                    email === acc.mail && mode === 'login' ? 'bg-blue-600/15 text-blue-300' : 'hover:bg-[#1b283d]'
                  }`}
                >
                  <span className="font-mono text-[11px]">{acc.mail}</span>
                  <Badge tone="neutral">{acc.role}</Badge>
                </button>
              ))}
            </div>
            <div className="border-t border-[#263449] pt-2 text-[10px] text-slate-400">
              Shared Demo Password: <code className="text-slate-200">NexusDemo@2026</code>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="p-7 md:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-[#263449] pb-4">
              <div>
                <h2 className="text-base font-semibold tracking-tight text-slate-100">
                  {mode === 'login' ? 'Sign in to workspace' : 'Create analyst account'}
                </h2>
                <p className="mt-0.5 text-xs text-slate-400">
                  {mode === 'login'
                    ? 'Access live analytics, ML forecasting, and route tools'
                    : 'Register under Nexus Retail & Logistics India'}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setMode(mode === 'login' ? 'register' : 'login');
                  setError('');
                }}
                className="text-xs font-medium text-blue-400 hover:text-blue-300"
              >
                {mode === 'login' ? 'Create account' : 'Back to sign in'}
              </button>
            </div>

            <form onSubmit={handleSubmit} className="mt-5 space-y-4">
              {mode === 'register' && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">Full Name</label>
                    <div className="relative">
                      <User className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Ananya Sharma"
                        className="h-9 w-full rounded-md border border-[#263449] bg-[#0B1220] pl-8 pr-3 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">Job Title</label>
                    <input
                      type="text"
                      required
                      value={jobTitle}
                      onChange={(e) => setJobTitle(e.target.value)}
                      className="h-9 w-full rounded-md border border-[#263449] bg-[#0B1220] px-3 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Work Email</label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="h-9 w-full rounded-md border border-[#263449] bg-[#0B1220] pl-9 pr-3 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="h-9 w-full rounded-md border border-[#263449] bg-[#0B1220] pl-9 pr-9 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((s) => !s)}
                    className="absolute right-2.5 top-2.5 text-slate-500 hover:text-slate-300"
                    aria-label="Toggle password visibility"
                  >
                    {showPassword ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                  </button>
                </div>
              </div>

              {error && (
                <div className="rounded-md border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-400">
                  {error}
                </div>
              )}

              <Button type="submit" disabled={submitting} className="w-full h-9 text-xs font-semibold">
                {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In to Dashboard' : 'Register & Continue'}
                <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </form>
          </div>

          <div className="mt-6 rounded-md border border-[#263449] bg-[#151F30] px-3.5 py-2.5 text-[11px] text-slate-400">
            All seeded metrics, warehouses, suppliers, and demand histories are labeled{' '}
            <span className="font-medium text-teal-400">DEMO DATA</span> for evaluation.
          </div>
        </div>
      </motion.div>
    </div>
  );
};
