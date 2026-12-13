'use client';

import React from 'react';
import { format } from 'date-fns';
import { CalendarEvent } from '@/lib/mock-data';
import { formatTime12h } from '@/lib/format';
import { Card } from '@/components/ui/Card';

const HOURS = Array.from({ length: 11 }, (_, i) => i + 8);

export function DayView({
  currentDate,
  events,
  selectedEventId,
  onSelectEvent,
}: {
  currentDate: Date;
  events: CalendarEvent[];
  selectedEventId: string | null;
  onSelectEvent: (ev: CalendarEvent) => void;
}) {
  const dayKey = format(currentDate, 'yyyy-MM-dd');

  return (
    <Card className="overflow-hidden">
      <div className="px-5 py-3.5 bg-[#F8FAFC] border-b border-[#E2E8F0]">
        <div className="text-[15px] font-semibold text-[#0F172A]">
          {format(currentDate, 'EEEE, d MMMM yyyy')}
        </div>
      </div>
      <div className="divide-y divide-[#E2E8F0]">
        {HOURS.map((h) => {
          const hourStr = String(h).padStart(2, '0');
          const slotEvents = events.filter(
            (e) => e.date === dayKey && e.startTime.startsWith(hourStr)
          );
          return (
            <div key={h} className="grid grid-cols-[88px_1fr] min-h-[60px]">
              <div className="px-3 py-3 text-[12px] text-[#64748B] text-right border-r border-[#E2E8F0]">
                {h > 12 ? `${h - 12}:00 PM` : h === 12 ? '12:00 PM' : `${h}:00 AM`}
              </div>
              <div className="p-2 space-y-1.5">
                {slotEvents.map((ev) => {
                  const isSelected = ev.id === selectedEventId;
                  return (
                    <button
                      key={ev.id}
                      type="button"
                      onClick={() => onSelectEvent(ev)}
                      className={`w-full text-left px-3 py-2 rounded-lg text-[13px] cursor-pointer flex items-center justify-between ${
                        ev.source === 'huddlepilot'
                          ? 'border-dashed'
                          : 'border-solid'
                      } ${
                        isSelected
                          ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                          : 'border border-[#CBD5E1] bg-white hover:bg-slate-50'
                      }`}
                    >
                      <span className="font-medium text-[#0F172A]">{ev.title}</span>
                      <span className="text-[12px] text-[#64748B]">
                        {formatTime12h(ev.startTime)} – {formatTime12h(ev.endTime)}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
