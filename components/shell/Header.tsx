'use client';

import React, { useState } from 'react';
import { LogIn, LogOut, Menu, Mic } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Button } from '@/components/ui/Button';
import { KeycapGroup } from '@/components/ui/Keycap';
import { LiveClock } from './LiveClock';
import { RemindersPopover } from './RemindersPopover';
import { AuthModal } from '@/components/auth/AuthModal';

export function Header({ onOpenMobileMenu }: { onOpenMobileMenu: () => void }) {
  const settings = useHuddleStore((s) => s.settings);
  const setVoiceOverlay = useHuddleStore((s) => s.setVoiceOverlay);
  const isAuthenticated = useHuddleStore((s) => s.isAuthenticated);
  const authUser = useHuddleStore((s) => s.authUser);
  const logoutFromBackend = useHuddleStore((s) => s.logoutFromBackend);
  const addToast = useHuddleStore((s) => s.addToast);

  const [authModalOpen, setAuthModalOpen] = useState(false);

  const triggerVoice = () => {
    setVoiceOverlay({
      isOpen: true,
      status: 'listening',
      interimText: '',
      triggeredBy: 'button',
      errorMessage: undefined,
    });
  };

  const handleLogout = async () => {
    await logoutFromBackend();
    addToast({ title: 'Signed out', variant: 'info' });
  };

  return (
    <>
      <header className="h-[72px] bg-white border-b border-[#E2E8F0] px-6 md:px-10 flex items-center justify-between gap-4 shrink-0">
        <div className="flex items-center gap-3 flex-wrap">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Open navigation menu"
            className="md:hidden p-2 rounded-lg border border-[#E2E8F0] text-[#0F172A] hover:bg-slate-50 cursor-pointer"
          >
            <Menu className="w-5 h-5" />
          </button>

          {isAuthenticated && authUser ? (
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-[13px] font-medium bg-emerald-50 border border-emerald-200 text-emerald-800">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              Live: {authUser.full_name}
            </span>
          ) : (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[13px] font-medium bg-[#FEF3C7] border border-[#FCD34D] text-[#92400E] hover:bg-amber-100 cursor-pointer"
            >
              <span>Demo Mode</span>
              <span className="underline ml-1">Sign In</span>
            </button>
          )}

          <LiveClock />
        </div>

        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <Button variant="outline" onClick={handleLogout} title="Sign Out">
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Sign Out</span>
            </Button>
          ) : (
            <Button variant="outline" onClick={() => setAuthModalOpen(true)}>
              <LogIn className="w-4 h-4" />
              <span className="hidden sm:inline">Sign In</span>
            </Button>
          )}

          <div className="relative group">
            <Button
              variant="navy"
              onClick={triggerVoice}
              aria-label={`Ask HuddlePilot (${settings.shortcut.label})`}
            >
              <Mic className="w-4 h-4" />
              <span>Ask HuddlePilot</span>
            </Button>
            <div className="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-0 top-full mt-2 bg-[#0B1A33] text-white text-[12px] px-2.5 py-1.5 rounded-lg shadow-lg whitespace-nowrap z-40 flex items-center gap-2">
              <span>Shortcut:</span>
              <KeycapGroup keys={settings.shortcut.keys} dark />
            </div>
          </div>

          <RemindersPopover />
        </div>
      </header>

      <AuthModal open={authModalOpen} onClose={() => setAuthModalOpen(false)} />
    </>
  );
}
