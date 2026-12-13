'use client';

import React, { useEffect, useState } from 'react';
import { addDays, addMonths, addWeeks, format, subDays, subMonths, subWeeks } from 'date-fns';
import { ChevronLeft, ChevronRight, Plus, RefreshCw } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { CalendarEvent } from '@/lib/mock-data';
import { connectGoogleAccount } from '@/lib/mock-api';
import { Button } from '@/components/ui/Button';
import { Segmented } from '@/components/ui/Segmented';
import { Modal } from '@/components/ui/Modal';
import { Skeleton } from '@/components/ui/Skeleton';
import { MonthGrid } from '@/components/calendar/MonthGrid';
import { WeekView } from '@/components/calendar/WeekView';
import { DayView } from '@/components/calendar/DayView';
import { EventDetail } from '@/components/calendar/EventDetail';

export default function CalendarPage() {
  const events = useHuddleStore((s) => s.events);
  const settings = useHuddleStore((s) => s.settings);
  const updateSettings = useHuddleStore((s) => s.updateSettings);
  const addEvent = useHuddleStore((s) => s.addEvent);
  const updateEvent = useHuddleStore((s) => s.updateEvent);
  const deleteEvent = useHuddleStore((s) => s.deleteEvent);
  const addToast = useHuddleStore((s) => s.addToast);

  const [currentDate, setCurrentDate] = useState(new Date(2026, 11, 1)); // December 2026
  const [view, setView] = useState<'month' | 'week' | 'day'>('month');
  const [selectedEventId, setSelectedEventId] = useState<string | null>('ev-1');
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);

  // Modal state for New / Edit Event
  const [eventModalOpen, setEventModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [evTitle, setEvTitle] = useState('');
  const [evDate, setEvDate] = useState('2026-12-13');
  const [evStart, setEvStart] = useState('10:00');
  const [evEnd, setEvEnd] = useState('10:45');
  const [evLocation, setEvLocation] = useState('Google Meet');

  useEffect(() => {
    const id = setTimeout(() => setLoading(false), 380);
    return () => clearTimeout(id);
  }, []);

  const selectedEvent = events.find((e) => e.id === selectedEventId) || null;

  const handlePrev = () => {
    if (view === 'month') setCurrentDate((d) => subMonths(d, 1));
    else if (view === 'week') setCurrentDate((d) => subWeeks(d, 1));
    else setCurrentDate((d) => subDays(d, 1));
  };

  const handleNext = () => {
    if (view === 'month') setCurrentDate((d) => addMonths(d, 1));
    else if (view === 'week') setCurrentDate((d) => addWeeks(d, 1));
    else setCurrentDate((d) => addDays(d, 1));
  };

  const handleConnectGoogle = async () => {
    setConnecting(true);
    await connectGoogleAccount(settings.googleAccountEmail);
    updateSettings({ googleAccountConnected: true });
    setConnecting(false);
    addToast({
      title: 'Google Calendar connected',
      description: `Connected as ${settings.googleAccountEmail}`,
      variant: 'success',
    });
  };

  const openNewEventModal = () => {
    setEditingId(null);
    setEvTitle('');
    setEvDate(format(new Date(), 'yyyy-MM-dd'));
    setEvStart('10:00');
    setEvEnd('10:45');
    setEvLocation('Google Meet');
    setEventModalOpen(true);
  };

  const openEditModal = (ev: CalendarEvent) => {
    setEditingId(ev.id);
    setEvTitle(ev.title);
    setEvDate(ev.date);
    setEvStart(ev.startTime);
    setEvEnd(ev.endTime);
    setEvLocation(ev.location);
    setEventModalOpen(true);
  };

  const handleSaveEvent = (e: React.FormEvent) => {
    e.preventDefault();
    if (!evTitle.trim()) return;
    if (editingId) {
      updateEvent(editingId, {
        title: evTitle.trim(),
        date: evDate,
        startTime: evStart,
        endTime: evEnd,
        location: evLocation,
      });
      addToast({ title: 'Event updated', variant: 'success' });
    } else {
      const created = addEvent({
        title: evTitle.trim(),
        date: evDate,
        startTime: evStart,
        endTime: evEnd,
        source: 'huddlepilot',
        status: 'Confirmed',
        attendees: ['Rahul Sharma'],
        location: evLocation,
      });
      setSelectedEventId(created.id);
      addToast({ title: 'Event created', variant: 'success' });
    }
    setEventModalOpen(false);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
        <div>
          <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
            Calendar
          </h1>
          <p className="text-[15px] text-[#64748B] mt-0.5">
            Your Google Calendar, plus follow-up meetings HuddlePilot detected in your conversations.
          </p>
        </div>

        <div className="flex flex-col items-start lg:items-end gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-[13px] font-medium bg-[#ECFDF5] text-[#047857]">
              {settings.googleAccountConnected
                ? `Google · ${settings.googleAccountEmail}`
                : 'Google · shared calendar'}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={connecting}
              onClick={handleConnectGoogle}
            >
              {connecting ? 'Connecting…' : 'Connect Google account'}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                addToast({ title: 'Calendar refreshed', variant: 'info' })
              }
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Refresh</span>
            </Button>
          </div>

          <Button variant="primary" onClick={openNewEventModal}>
            <Plus className="w-4 h-4" />
            <span>New Event</span>
          </Button>
        </div>
      </div>

      {/* Toolbar */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCurrentDate(new Date())}
            >
              Today
            </Button>

            <div className="inline-flex items-center border border-[#E2E8F0] rounded-lg bg-white overflow-hidden">
              <button
                type="button"
                onClick={handlePrev}
                aria-label="Previous"
                className="p-2 hover:bg-slate-50 border-r border-[#E2E8F0] cursor-pointer"
              >
                <ChevronLeft className="w-4 h-4 text-[#0F172A]" />
              </button>
              <button
                type="button"
                onClick={handleNext}
                aria-label="Next"
                className="p-2 hover:bg-slate-50 cursor-pointer"
              >
                <ChevronRight className="w-4 h-4 text-[#0F172A]" />
              </button>
            </div>

            <h2 className="text-[20px] font-semibold text-[#0F172A] ml-1">
              {format(currentDate, 'MMMM yyyy')}
            </h2>
          </div>

          <Segmented
            value={view}
            onChange={setView}
            options={[
              { value: 'month', label: 'Month' },
              { value: 'week', label: 'Week' },
              { value: 'day', label: 'Day' },
            ]}
          />
        </div>

        {/* Legend */}
        <div className="flex items-center gap-5 text-[13px] text-[#64748B]">
          <span className="inline-flex items-center gap-2">
            <span className="w-3 h-3 rounded-full border-2 border-[#64748B]" />
            Google Calendar
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="w-3 h-3 rounded-full border-2 border-dashed border-[#64748B]" />
            HuddlePilot only (Demo)
          </span>
        </div>
      </div>

      {/* Main Grid + Detail Panel */}
      {loading ? (
        <Skeleton className="h-[640px] w-full rounded-xl" />
      ) : (
        <div
          className={`grid gap-6 items-start ${
            selectedEvent
              ? 'grid-cols-1 lg:grid-cols-[1fr_340px] xl:grid-cols-[1fr_380px]'
              : 'grid-cols-1'
          }`}
        >
          <div>
            {view === 'month' && (
              <MonthGrid
                currentDate={currentDate}
                events={events}
                selectedEventId={selectedEventId}
                onSelectEvent={(ev) => setSelectedEventId(ev.id)}
              />
            )}
            {view === 'week' && (
              <WeekView
                currentDate={currentDate}
                events={events}
                selectedEventId={selectedEventId}
                onSelectEvent={(ev) => setSelectedEventId(ev.id)}
              />
            )}
            {view === 'day' && (
              <DayView
                currentDate={currentDate}
                events={events}
                selectedEventId={selectedEventId}
                onSelectEvent={(ev) => setSelectedEventId(ev.id)}
              />
            )}
          </div>

          {selectedEvent && (
            <EventDetail
              event={selectedEvent}
              onClose={() => setSelectedEventId(null)}
              onEdit={openEditModal}
              onCancelEvent={(ev) => {
                deleteEvent(ev.id);
                setSelectedEventId(null);
                addToast({
                  title: 'Event cancelled',
                  description: ev.title,
                  variant: 'warning',
                });
              }}
            />
          )}
        </div>
      )}

      {/* New / Edit Event Modal */}
      <Modal
        open={eventModalOpen}
        onClose={() => setEventModalOpen(false)}
        title={editingId ? 'Edit Event' : 'New Event'}
      >
        <form onSubmit={handleSaveEvent} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="ev-title" className="block text-[14px] font-medium text-[#0F172A]">
              Event Title
            </label>
            <input
              id="ev-title"
              type="text"
              value={evTitle}
              onChange={(e) => setEvTitle(e.target.value)}
              placeholder="e.g., Sprint Planning"
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <label htmlFor="ev-date" className="block text-[13px] font-medium text-[#0F172A]">
                Date
              </label>
              <input
                id="ev-date"
                type="date"
                value={evDate}
                onChange={(e) => setEvDate(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px]"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="ev-start" className="block text-[13px] font-medium text-[#0F172A]">
                Start
              </label>
              <input
                id="ev-start"
                type="time"
                value={evStart}
                onChange={(e) => setEvStart(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px]"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="ev-end" className="block text-[13px] font-medium text-[#0F172A]">
                End
              </label>
              <input
                id="ev-end"
                type="time"
                value={evEnd}
                onChange={(e) => setEvEnd(e.target.value)}
                className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px]"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="ev-loc" className="block text-[14px] font-medium text-[#0F172A]">
              Location
            </label>
            <input
              id="ev-loc"
              type="text"
              value={evLocation}
              onChange={(e) => setEvLocation(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px]"
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" onClick={() => setEventModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Event
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
