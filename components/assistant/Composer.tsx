'use client';

import React from 'react';
import { Mic, Send } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Button } from '@/components/ui/Button';

export function Composer({
  value,
  onChange,
  onSend,
  disabled,
}: {
  value: string;
  onChange: (val: string) => void;
  onSend: () => void;
  disabled?: boolean;
}) {
  const settings = useHuddleStore((s) => s.settings);
  const voiceOverlay = useHuddleStore((s) => s.voiceOverlay);
  const setVoiceOverlay = useHuddleStore((s) => s.setVoiceOverlay);

  const isListening = voiceOverlay.isOpen && voiceOverlay.status === 'listening';

  const handleMic = () => {
    setVoiceOverlay({
      isOpen: true,
      status: 'listening',
      interimText: '',
      triggeredBy: 'button',
      errorMessage: undefined,
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!value.trim() || disabled) return;
    onSend();
  };

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-2.5">
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={`Type a command or press ${settings.shortcut.label} to speak`}
        aria-label="Assistant command input"
        className="flex-1 h-11 px-4 rounded-lg border border-[#E2E8F0] bg-white text-[15px] text-[#0F172A] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
      />

      <button
        type="button"
        onClick={handleMic}
        aria-label="Speak command"
        className={`w-11 h-11 rounded-full flex items-center justify-center text-white transition-colors cursor-pointer shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0B65C2] ${
          isListening
            ? 'bg-[#C81E1E] animate-pulse'
            : 'bg-[#0B1A33] hover:bg-[#16294A]'
        }`}
      >
        <Mic className="w-5 h-5" />
      </button>

      <Button
        type="submit"
        variant="primary"
        className="h-11 px-5"
        disabled={!value.trim() || disabled}
      >
        <Send className="w-4 h-4" />
        <span>Send</span>
      </Button>
    </form>
  );
}
