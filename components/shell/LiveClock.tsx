'use client';

import React, { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';
import { formatKolkataClock } from '@/lib/format';

export function LiveClock() {
  const [text, setText] = useState<string>('');

  useEffect(() => {
    const update = () => setText(formatKolkataClock(new Date()));
    update();
    const id = setInterval(update, 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white border border-[#E2E8F0] text-[13px] font-medium text-[#0F172A] tabular-nums">
      <Clock className="w-4 h-4 text-[#0B65C2] shrink-0" />
      <span>{text || '—'}</span>
    </div>
  );
}
