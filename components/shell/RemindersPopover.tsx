'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Bell, AlertTriangle, Clock, CalendarClock } from 'lucide-react';
import { MOCK_REMINDERS } from '@/lib/mock-data';
import { Button } from '@/components/ui/Button';

export function RemindersPopover() {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    window.addEventListener('mousedown', onDown);
    return () => window.removeEventListener('mousedown', onDown);
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <Button
        variant="outline"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="true"
      >
        <Bell className="w-4 h-4 text-[#0F172A]" />
        <span>Reminders</span>
      </Button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 bg-white rounded-xl border border-[#E2E8F0] shadow-lg z-40 overflow-hidden animate-page-enter">
          <div className="px-4 py-3 border-b border-[#E2E8F0] flex items-center justify-between">
            <span className="text-[14px] font-semibold text-[#0F172A]">Reminders</span>
            <span className="text-[12px] font-medium text-[#64748B]">
              {MOCK_REMINDERS.length} active
            </span>
          </div>
          <div className="divide-y divide-[#E2E8F0]">
            {MOCK_REMINDERS.map((item) => (
              <div key={item.id} className="px-4 py-3 flex items-start gap-3 hover:bg-slate-50">
                <div className="mt-0.5 shrink-0">
                  {item.type === 'overdue' ? (
                    <AlertTriangle className="w-4 h-4 text-[#C81E1E]" />
                  ) : item.type === 'daily' ? (
                    <Clock className="w-4 h-4 text-[#0B65C2]" />
                  ) : (
                    <CalendarClock className="w-4 h-4 text-[#B45309]" />
                  )}
                </div>
                <div className="min-w-0">
                  <p className="text-[13px] font-medium text-[#0F172A] leading-snug">
                    {item.title}
                  </p>
                  <p className="text-[12px] text-[#64748B] mt-0.5">{item.timeLabel}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
