'use client';

import React from 'react';
import { Menu, Mic } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Button } from '@/components/ui/Button';
import { KeycapGroup } from '@/components/ui/Keycap';
import { LiveClock } from './LiveClock';
import { RemindersPopover } from './RemindersPopover';

export function Header({ onOpenMobileMenu }: { onOpenMobileMenu: () => void }) {
  const settings = useHuddleStore((s) => s.settings);
  const setVoiceOverlay = useHuddleStore((s) => s.setVoiceOverlay);

  const triggerVoice = () => {
    setVoiceOverlay({
      isOpen: true,
      status: 'listening',
      interimText: '',
      triggeredBy: 'button',
      errorMessage: undefined,
    });
  };

  return (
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

        <span className="inline-flex items-center px-3 py-1 rounded-full text-[13px] font-medium bg-[#FEF3C7] border border-[#FCD34D] text-[#92400E]">
          Demo Mode
        </span>

        <LiveClock />
      </div>

      <div className="flex items-center gap-3">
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
  );
}
