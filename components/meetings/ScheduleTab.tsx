'use client';

import React, { useState } from 'react';
import { CalendarPlus, Check, Clock, Users } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { scheduleMeeting } from '@/lib/api/meetings';
import { formatLongDate, formatTime12h } from '@/lib/format';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

export function ScheduleTab() {
  const followUps = useHuddleStore((s) => s.followUps);
  const team = useHuddleStore((s) => s.team);
  const addEvent = useHuddleStore((s) => s.addEvent);
  const markFollowUpAdded = useHuddleStore((s) => s.markFollowUpAdded);
  const addToast = useHuddleStore((s) => s.addToast);
  const isAuthenticated = useHuddleStore((s) => s.isAuthenticated);
  const activeTeamId = useHuddleStore((s) => s.activeTeamId);
  const hydrateFromBackend = useHuddleStore((s) => s.hydrateFromBackend);

  const [title, setTitle] = useState('');
  const [date, setDate] = useState('2026-12-14');
  const [time, setTime] = useState('10:00');
  const [duration, setDuration] = useState('30');
  const [selectedAttendees, setSelectedAttendees] = useState<string[]>([
    'Rahul Sharma',
    'Priya Nair',
  ]);

  const toggleAttendee = (name: string) => {
    setSelectedAttendees((prev) =>
      prev.includes(name) ? prev.filter((a) => a !== name) : [...prev, name]
    );
  };

  const handleSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      addToast({ title: 'Enter a meeting title', variant: 'warning' });
      return;
    }

    if (isAuthenticated && activeTeamId) {
      try {
        const isoStart = new Date(`${date}T${time}:00`).toISOString();
        const res = await scheduleMeeting({
          team_id: activeTeamId,
          title: title.trim(),
          start_time: isoStart,
          duration_minutes: parseInt(duration, 10),
          include_entire_team: true,
          confirm: true,
        });
        if (res.status === 'CONFLICT') {
          addToast({
            title: 'Scheduling conflict detected',
            description: 'One or more participants are busy at that time.',
            variant: 'warning',
          });
          return;
        }
        await hydrateFromBackend();
        setTitle('');
        addToast({
          title: 'Meeting scheduled',
          description: `${title.trim()} synced across team planners.`,
          variant: 'success',
        });
        return;
      } catch (err) {
        addToast({
          title: 'Failed to schedule meeting',
          description: err instanceof Error ? err.message : 'Backend error',
          variant: 'error',
        });
        return;
      }
    }

    const [hh, mm] = time.split(':').map((v) => parseInt(v, 10));
    const totalEndMin = hh * 60 + mm + parseInt(duration, 10);
    const endHH = String(Math.floor(totalEndMin / 60) % 24).padStart(2, '0');
    const endMM = String(totalEndMin % 60).padStart(2, '0');

    addEvent({
      title: title.trim(),
      date,
      startTime: time,
      endTime: `${endHH}:${endMM}`,
      source: 'huddlepilot',
      status: 'Confirmed',
      attendees: selectedAttendees,
      location: 'Google Meet',
    });

    setTitle('');
    addToast({
      title: 'Meeting scheduled',
      description: `${title.trim()} added to Calendar.`,
      variant: 'success',
    });
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[1.2fr_1fr] gap-6 items-start">
      {/* Detected follow-up meetings */}
      <Card className="p-6 space-y-4">
        <div>
          <h2 className="text-[18px] font-medium text-[#0F172A]">
            Detected Follow-up Meetings
          </h2>
          <p className="text-[14px] text-[#64748B] mt-0.5">
            HuddlePilot found these follow-ups in your recent transcripts.
          </p>
        </div>

        <div className="divide-y divide-[#E2E8F0]">
          {followUps.map((fu) => (
            <div
              key={fu.id}
              className="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="text-[15px] font-semibold text-[#0F172A]">
                  {fu.title}
                </div>
                <div className="text-[13px] text-[#64748B] flex flex-wrap items-center gap-3">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    {formatLongDate(fu.suggestedDate)} · {formatTime12h(fu.startTime)}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Users className="w-3.5 h-3.5" />
                    {fu.attendees.join(', ')}
                  </span>
                </div>
                <div className="text-[12px] text-[#64748B]">
                  From: {fu.fromMeeting}
                </div>
              </div>

              {fu.addedToCalendar ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[13px] font-medium bg-[#ECFDF5] text-[#047857] shrink-0">
                  <Check className="w-4 h-4" />
                  Added
                </span>
              ) : (
                <Button
                  variant="outline"
                  size="sm"
                  className="shrink-0"
                  onClick={() => {
                    addEvent({
                      title: fu.title,
                      date: fu.suggestedDate,
                      startTime: fu.startTime,
                      endTime: fu.endTime,
                      source: 'huddlepilot',
                      status: 'Confirmed',
                      attendees: fu.attendees,
                      location: 'Google Meet',
                    });
                    markFollowUpAdded(fu.id);
                    addToast({
                      title: 'Added to Calendar',
                      description: fu.title,
                      variant: 'success',
                    });
                  }}
                >
                  <CalendarPlus className="w-4 h-4 text-[#0B65C2]" />
                  <span>Add to calendar</span>
                </Button>
              )}
            </div>
          ))}
        </div>
      </Card>

      {/* Schedule a meeting form */}
      <Card className="p-6">
        <h2 className="text-[18px] font-medium text-[#0F172A] mb-4">
          Schedule a meeting
        </h2>

        <form onSubmit={handleSchedule} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="sched-title" className="block text-[14px] font-medium text-[#0F172A]">
              Meeting Title
            </label>
            <input
              id="sched-title"
              type="text"
              placeholder="e.g., Sprint Review & API Check"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <label htmlFor="sched-date" className="block text-[13px] font-medium text-[#0F172A]">
                Date
              </label>
              <input
                id="sched-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="sched-time" className="block text-[13px] font-medium text-[#0F172A]">
                Time
              </label>
              <input
                id="sched-time"
                type="time"
                value={time}
                onChange={(e) => setTime(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="sched-dur" className="block text-[13px] font-medium text-[#0F172A]">
                Duration
              </label>
              <select
                id="sched-dur"
                value={duration}
                onChange={(e) => setDuration(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] bg-white text-[13px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
              >
                <option value="15">15 min</option>
                <option value="30">30 min</option>
                <option value="45">45 min</option>
                <option value="60">60 min</option>
              </select>
            </div>
          </div>

          <div className="space-y-2">
            <span className="block text-[14px] font-medium text-[#0F172A]">
              Attendees
            </span>
            <div className="flex flex-wrap gap-2">
              {team.map((m) => {
                const selected = selectedAttendees.includes(m.name);
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => toggleAttendee(m.name)}
                    className={`px-3 py-1.5 rounded-lg text-[13px] font-medium border transition-colors cursor-pointer ${
                      selected
                        ? 'bg-[#EFF6FF] border-[#0B65C2] text-[#0B65C2]'
                        : 'bg-white border-[#E2E8F0] text-[#64748B] hover:text-[#0F172A]'
                    }`}
                  >
                    {m.name}
                  </button>
                );
              })}
            </div>
          </div>

          <Button type="submit" variant="primary" className="w-full">
            Schedule Meeting
          </Button>
        </form>
      </Card>
    </div>
  );
}
