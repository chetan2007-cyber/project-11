'use client';

import React from 'react';
import {
  addDays,
  endOfMonth,
  endOfWeek,
  format,
  isSameDay,
  isSameMonth,
  startOfMonth,
  startOfWeek,
} from 'date-fns';
import { CalendarEvent } from '@/lib/mock-data';
import { formatChipTime } from '@/lib/format';
import { Card } from '@/components/ui/Card';

const WEEKDAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];

export function MonthGrid({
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
  const monthStart = startOfMonth(currentDate);
  const monthEnd = endOfMonth(monthStart);
  const gridStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const gridEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });

  const days: Date[] = [];
  let cursor = gridStart;
  while (cursor <= gridEnd) {
    days.push(cursor);
    cursor = addDays(cursor, 1);
  }

  const today = new Date();

  return (
    <Card className="overflow-hidden">
      <div className="grid grid-cols-7 border-b border-[#E2E8F0] bg-[#F8FAFC]">
        {WEEKDAYS.map((wd) => (
          <div
            key={wd}
            className="px-3 py-2.5 text-[12px] font-semibold uppercase tracking-wider text-[#64748B] border-r last:border-r-0 border-[#E2E8F0]"
          >
            {wd}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-7">
        {days.map((day) => {
          const inMonth = isSameMonth(day, monthStart);
          const isToday = isSameDay(day, today);
          const dayKey = format(day, 'yyyy-MM-dd');
          const dayEvents = events.filter((e) => e.date === dayKey);

          return (
            <div
              key={dayKey}
              className={`min-h-[120px] p-2 border-r border-b border-[#E2E8F0] flex flex-col gap-1.5 ${
                inMonth ? 'bg-white' : 'bg-[#F8FAFC]/75'
              }`}
            >
              <div className="flex items-center justify-between">
                <span
                  className={`inline-flex items-center justify-center w-7 h-7 text-[13px] font-medium rounded-full ${
                    isToday
                      ? 'bg-[#0B65C2] text-white font-semibold'
                      : inMonth
                      ? 'text-[#0F172A]'
                      : 'text-[#94A3B8]'
                  }`}
                >
                  {format(day, 'd')}
                </span>
              </div>

              <div className="space-y-1">
                {dayEvents.map((ev) => {
                  const isSelected = ev.id === selectedEventId;
                  const isHuddle = ev.source === 'huddlepilot';
                  return (
                    <button
                      key={ev.id}
                      type="button"
                      onClick={() => onSelectEvent(ev)}
                      className={`w-full text-left px-2 py-1 rounded text-[12px] truncate transition-colors cursor-pointer ${
                        isHuddle ? 'border-dashed' : 'border-solid'
                      } ${
                        isSelected
                          ? 'border-2 border-[#0B65C2] bg-[#EFF6FF] text-[#0F172A] font-medium'
                          : 'border border-[#CBD5E1] bg-white hover:bg-slate-50 text-[#0F172A]'
                      }`}
                    >
                      <span className="text-[#64748B] mr-1">
                        {formatChipTime(ev.startTime)}
                      </span>
                      <span>{ev.title}</span>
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
