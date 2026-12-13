'use client';

import React from 'react';
import Link from 'next/link';
import { Mic } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

export function TalkCard() {
  const setVoiceOverlay = useHuddleStore((s) => s.setVoiceOverlay);

  const handleStartTalking = () => {
    setVoiceOverlay({
      isOpen: true,
      status: 'listening',
      interimText: '',
      triggeredBy: 'button',
      errorMessage: undefined,
    });
  };

  return (
    <Card className="p-6 flex flex-col justify-between h-full">
      <div>
        <div className="w-14 h-14 rounded-full bg-[#EFF6FF] flex items-center justify-center">
          <Mic className="w-6 h-6 text-[#0B65C2]" />
        </div>

        <h2 className="text-[18px] font-medium text-[#0F172A] mt-5">
          Talk to HuddlePilot
        </h2>
        <p className="text-[15px] text-[#64748B] mt-2 leading-relaxed">
          Manage tasks and meetings by voice, in English, Kannada, Hindi, Tamil or Telugu.
        </p>

        <div className="mt-5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-4 py-3 text-[14px] italic text-[#475569]">
          &ldquo;Am I free today at 3 PM?&rdquo;
        </div>
      </div>

      <div className="mt-6 flex items-center gap-3 pt-2">
        <Button
          variant="navy"
          className="flex-1"
          onClick={handleStartTalking}
        >
          <Mic className="w-4 h-4" />
          <span>Start talking</span>
        </Button>
        <Link href="/assistant">
          <Button variant="outline">Open</Button>
        </Link>
      </div>
    </Card>
  );
}
