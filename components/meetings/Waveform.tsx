'use client';

import React from 'react';
import { useMicLevel } from '@/hooks/useMicLevel';

export function Waveform({ active }: { active: boolean }) {
  const { levels, hasRealMic } = useMicLevel(active, 24);

  return (
    <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-4 py-3 flex items-center justify-center gap-1.5 h-16">
      {levels.map((lvl, i) => (
        <span
          key={i}
          className={`w-1.5 rounded-full bg-[#0B65C2] transition-all duration-75 ${
            !hasRealMic ? 'animate-wave-bar' : ''
          }`}
          style={{
            height: hasRealMic ? `${Math.max(8, Math.round(lvl * 38))}px` : '32px',
            animationDelay: !hasRealMic ? `${(i % 7) * 95}ms` : undefined,
          }}
        />
      ))}
    </div>
  );
}
