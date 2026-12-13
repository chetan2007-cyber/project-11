'use client';

import React, { useState } from 'react';
import { Loader2, LogIn, UserPlus } from 'lucide-react';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { useHuddleStore } from '@/lib/store';

export function AuthModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const login = useHuddleStore((s) => s.loginWithBackend);
  const register = useHuddleStore((s) => s.registerWithBackend);
  const addToast = useHuddleStore((s) => s.addToast);

  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [language, setLanguage] = useState<'en' | 'kn'>('en');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'login') {
        await login(email.trim(), password);
        addToast({ title: 'Signed in to HuddlePilot', variant: 'success' });
      } else {
        await register({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          preferred_language: language,
        });
        addToast({ title: 'Account created & connected', variant: 'success' });
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={mode === 'login' ? 'Sign in to HuddlePilot' : 'Create HuddlePilot Account'}
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <p className="text-[13px] text-[#64748B]">
          Connect to the live FastAPI + PostgreSQL backend.
        </p>
        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-[13px]">
            {error}
          </div>
        )}

        {mode === 'register' && (
          <div>
            <label className="block text-[13px] font-medium text-[#0F172A] mb-1">
              Full Name
            </label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Rahul Sharma"
              className="w-full px-3 py-2 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>
        )}

        <div>
          <label className="block text-[13px] font-medium text-[#0F172A] mb-1">
            Work Email
          </label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@company.com"
            className="w-full px-3 py-2 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          />
        </div>

        <div>
          <label className="block text-[13px] font-medium text-[#0F172A] mb-1">
            Password
          </label>
          <input
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Min 8 characters"
            className="w-full px-3 py-2 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          />
        </div>

        {mode === 'register' && (
          <div>
            <label className="block text-[13px] font-medium text-[#0F172A] mb-1">
              Preferred Language
            </label>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value as 'en' | 'kn')}
              className="w-full px-3 py-2 rounded-lg border border-[#E2E8F0] text-[14px] bg-white"
            >
              <option value="en">English (en)</option>
              <option value="kn">Kannada (kn)</option>
            </select>
          </div>
        )}

        <div className="flex items-center justify-between pt-2">
          <button
            type="button"
            onClick={() => {
              setMode(mode === 'login' ? 'register' : 'login');
              setError(null);
            }}
            className="text-[13px] text-[#0B65C2] hover:underline cursor-pointer"
          >
            {mode === 'login' ? 'Need an account? Register' : 'Already have an account? Sign in'}
          </button>

          <Button type="submit" variant="primary" disabled={loading}>
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : mode === 'login' ? (
              <LogIn className="w-4 h-4" />
            ) : (
              <UserPlus className="w-4 h-4" />
            )}
            <span>{mode === 'login' ? 'Sign In' : 'Create Account'}</span>
          </Button>
        </div>
      </form>
    </Modal>
  );
}
