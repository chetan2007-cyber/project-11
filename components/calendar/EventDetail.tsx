'use client';

import React from 'react';
import { Clock, MapPin, Pencil, Trash2, Users, X } from 'lucide-react';
import { CalendarEvent } from '@/lib/mock-data';
import { formatLongDate, formatTime12h } from '@/lib/format';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

export function EventDetail({
  event,
  onClose,
  onEdit,
  onCancelEvent,
}: {
  event: CalendarEvent;
  onClose: () => void;
  onEdit: (ev: CalendarEvent) => void;
  onCancelEvent: (ev: CalendarEvent) => void;
}) {
  return (
    <Card className="p-6 flex flex-col justify-between gap-6">
      <div className="space-y-5">
        {/* Title & close */}
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-[22px] font-semibold text-[#0F172A] leading-snug">
            {event.title}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close event details"
            className="text-[#64748B] hover:text-[#0F172A] p-1 rounded-lg hover:bg-slate-100 cursor-pointer shrink-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Status & Source badges */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[12px] font-medium bg-slate-100 text-[#475569]">
            {event.status}
          </span>
          {event.source === 'huddlepilot' ? (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[12px] font-medium border border-dashed border-[#94A3B8] text-[#475569]">
              HuddlePilot only · Demo
            </span>
          ) : (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[12px] font-medium border border-[#CBD5E1] text-[#475569]">
              Google Calendar
            </span>
          )}
        </div>

        {/* Icon rows */}
        <div className="space-y-4 pt-1">
          <div className="flex items-start gap-3">
            <Clock className="w-4 h-4 text-[#64748B] mt-1 shrink-0" />
            <div>
              <div className="text-[14px] font-medium text-[#0F172A]">
                {formatLongDate(event.date)}
              </div>
              <div className="text-[13px] text-[#64748B] mt-0.5">
                {formatTime12h(event.startTime)} – {formatTime12h(event.endTime)} IST
              </div>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Users className="w-4 h-4 text-[#64748B] mt-1 shrink-0" />
            <div className="space-y-0.5">
              {event.attendees.map((att) => (
                <div key={att} className="text-[14px] text-[#0F172A]">
                  {att}
                </div>
              ))}
            </div>
          </div>

          <div className="flex items-start gap-3">
            <MapPin className="w-4 h-4 text-[#64748B] mt-1 shrink-0" />
            <div className="text-[14px] text-[#0F172A]">{event.location}</div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="pt-4 border-t border-[#E2E8F0] flex items-center justify-between">
        <Button variant="outline" size="sm" onClick={() => onEdit(event)}>
          <Pencil className="w-3.5 h-3.5" />
          <span>Edit</span>
        </Button>

        <button
          type="button"
          onClick={() => onCancelEvent(event)}
          className="inline-flex items-center gap-1.5 text-[14px] font-medium text-[#C81E1E] hover:underline cursor-pointer px-2 py-1"
        >
          <Trash2 className="w-4 h-4" />
          <span>Cancel</span>
        </button>
      </div>
    </Card>
  );
}
