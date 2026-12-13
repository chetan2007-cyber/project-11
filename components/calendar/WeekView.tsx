'use client';

import React from 'react';
import { addDays, format, startOfWeek } from 'date-fns';
import { CalendarEvent } from '@/lib/mock-data';
import { formatChipTime } from '@/lib/format';
import { Card } from '@/components/ui/Card';

const HOURS = Array.from({ length: 11 }, (_, i) => i + 8); // 8:00 - 18:00

export function WeekView({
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
  const weekStart = startOfWeek(currentDate, { weekStartsOn: 1 });
  const days = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));

  return (
    <Card className="overflow-x-auto">
      <div className="min-w-[780px]">
        <div className="grid grid-cols-[72px_repeat(7,1fr)] border-b border-[#E2E8F0] bg-[#F8FAFC]">
          <div className="p-3" />
          {days.map((d) => (
            <div
              key={d.toISOString()}
              className="p-3 text-center border-l border-[#E2E8F0]"
            >
              <div className="text-[11px] font-semibold uppercase text-[#64748B]">
                {format(d, 'EEE')}
              </div>
              <div className="text-[15px] font-semibold text-[#0F172A] mt-0.5">
                {format(d, 'd MMM')}
              </div>
            </div>
          ))}
        </div>

        <div className="divide-y divide-[#E2E8F0]">
          {HOURS.map((h) => {
            const hourStr = String(h).padStart(2, '0');
            return (
              <div
                key={h}
                className="grid grid-cols-[72px_repeat(7,1fr)] min-h-[56px]"
              >
                <div className="px-2 py-2 text-[12px] text-[#64748B] text-right pr-3">
                  {h > 12 ? `${h - 12} PM` : h === 12 ? '12 PM' : `${h} AM`}
                </div>
                {days.map((d) => {
                  const dayKey = format(d, 'yyyy-MM-dd');
                  const slotEvents = events.filter(
                    (e) => e.date === dayKey && e.startTime.startsWith(hourStr)
                  );
                  return (
                    <div
                      key={dayKey}
                      className="p-1 border-l border-[#E2E8F0] space-y-1"
                    >
                      {slotEvents.map((ev) => {
                        const isSelected = ev.id === selectedEventId;
                        return (
                          <button
                            key={ev.id}
                            type="button"
                            onClick={() => onSelectEvent(ev)}
                            className={`w-full text-left px-2 py-1 rounded text-[12px] truncate cursor-pointer ${
                              ev.source === 'huddlepilot'
                                ? 'border-dashed'
                                : 'border-solid'
                            } ${
                              isSelected
                                ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                                : 'border border-[#CBD5E1] bg-white hover:bg-slate-50'
                            }`}
                          >
                            <span className="text-[#64748B] mr-1">
                              {formatChipTime(ev.startTime)}
                            </span>
                            {ev.title}
                          </button>
                        );
                      })}
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>
    </Card>
  );
}
