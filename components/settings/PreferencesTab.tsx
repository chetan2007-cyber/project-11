'use client';

import React, { useEffect, useState } from 'react';
import { Bell, Clock, Settings as SettingsIcon, Volume2 } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { UserSettings } from '@/lib/mock-data';
import { speakText } from '@/hooks/useSpeech';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { ShortcutRecorder } from './ShortcutRecorder';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function PreferencesTab() {
  const savedSettings = useHuddleStore((s) => s.settings);
  const updateSettings = useHuddleStore((s) => s.updateSettings);
  const addToast = useHuddleStore((s) => s.addToast);

  const [draft, setDraft] = useState<UserSettings>(savedSettings);
  const [notifPerm, setNotifPerm] = useState<string>('default');

  useEffect(() => {
    setDraft(savedSettings);
  }, [savedSettings]);

  useEffect(() => {
    if (typeof window !== 'undefined' && 'Notification' in window) {
      setNotifPerm(Notification.permission);
    }
  }, []);

  const toggleDay = (day: string) => {
    setDraft((d) => ({
      ...d,
      workingDays: d.workingDays.includes(day)
        ? d.workingDays.filter((item) => item !== day)
        : [...d.workingDays, day],
    }));
  };

  const handleSave = () => {
    updateSettings(draft);
    addToast({
      title: 'Settings saved',
      description: 'Your preferences and voice shortcut have been updated.',
      variant: 'success',
    });
  };

  const handleRequestNotif = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) {
      addToast({
        title: 'Notifications not supported in this browser',
        variant: 'warning',
      });
      return;
    }
    try {
      const res = await Notification.requestPermission();
      setNotifPerm(res);
      addToast({
        title: `Notification permission: ${res}`,
        variant: res === 'granted' ? 'success' : 'info',
      });
    } catch {
      addToast({ title: 'Could not request notification permission', variant: 'warning' });
    }
  };

  return (
    <Card className="p-6 md:p-7 divide-y divide-[#E2E8F0]">
      {/* 1. Working Hours */}
      <div className="pb-6 space-y-5">
        <div className="flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-[#0F172A]" />
          <h3 className="text-[17px] font-semibold text-[#0F172A]">Working Hours</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="space-y-1.5">
            <label htmlFor="work-start" className="block text-[14px] font-medium text-[#0F172A]">
              Workday Start
            </label>
            <div className="relative">
              <Clock className="w-4 h-4 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                id="work-start"
                type="time"
                value={draft.workdayStart}
                onChange={(e) => setDraft({ ...draft, workdayStart: e.target.value })}
                className="w-full h-10 pl-9 pr-3 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="work-end" className="block text-[14px] font-medium text-[#0F172A]">
              Workday End
            </label>
            <div className="relative">
              <Clock className="w-4 h-4 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                id="work-end"
                type="time"
                value={draft.workdayEnd}
                onChange={(e) => setDraft({ ...draft, workdayEnd: e.target.value })}
                className="w-full h-10 pl-9 pr-3 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="work-tz" className="block text-[14px] font-medium text-[#0F172A]">
              Timezone
            </label>
            <select
              id="work-tz"
              value={draft.timezone}
              onChange={(e) => setDraft({ ...draft, timezone: e.target.value })}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              <option>Asia/Kolkata (IST)</option>
              <option>UTC</option>
              <option>America/New_York (EST)</option>
            </select>
          </div>
        </div>

        <div className="space-y-2">
          <span className="block text-[14px] font-medium text-[#0F172A]">
            Working Days
          </span>
          <div className="flex flex-wrap gap-2">
            {DAYS.map((day) => {
              const selected = draft.workingDays.includes(day);
              return (
                <button
                  key={day}
                  type="button"
                  onClick={() => toggleDay(day)}
                  className={`px-4 py-1.5 rounded-lg text-[14px] font-medium border transition-colors cursor-pointer ${
                    selected
                      ? 'bg-[#0B65C2] text-white border-[#0B65C2]'
                      : 'bg-white text-[#0F172A] border-[#E2E8F0] hover:bg-slate-50'
                  }`}
                >
                  {day}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* 2. Voice Activation Shortcut (NEW) */}
      <div className="py-6">
        <ShortcutRecorder
          value={draft.shortcut}
          onChange={(shortcut) => setDraft({ ...draft, shortcut })}
        />
      </div>

      {/* 3. Voice Reminders & Language */}
      <div className="py-6 space-y-5">
        <h3 className="text-[17px] font-semibold text-[#0F172A]">
          Voice Reminders &amp; Language
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="space-y-1.5">
            <label htmlFor="pref-lang" className="block text-[14px] font-medium text-[#0F172A]">
              Preferred Language
            </label>
            <select
              id="pref-lang"
              value={draft.preferredLanguage}
              onChange={(e) => setDraft({ ...draft, preferredLanguage: e.target.value })}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              <option value="en-IN">English (en-IN)</option>
              <option value="kn-IN">Kannada (kn-IN)</option>
              <option value="hi-IN">Hindi (hi-IN)</option>
              <option value="ta-IN">Tamil (ta-IN)</option>
              <option value="te-IN">Telugu (te-IN)</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="adv-rem" className="block text-[14px] font-medium text-[#0F172A]">
              Meeting Advance Reminder
            </label>
            <select
              id="adv-rem"
              value={draft.advanceReminderMinutes}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  advanceReminderMinutes: parseInt(e.target.value, 10),
                })
              }
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              <option value={5}>5 minutes before</option>
              <option value={10}>10 minutes before</option>
              <option value={15}>15 minutes before</option>
              <option value={30}>30 minutes before</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="voice-vol" className="block text-[14px] font-medium text-[#0F172A]">
              Voice Volume ({draft.voiceVolume}%)
            </label>
            <input
              id="voice-vol"
              type="range"
              min={0}
              max={100}
              value={draft.voiceVolume}
              onChange={(e) =>
                setDraft({ ...draft, voiceVolume: parseInt(e.target.value, 10) })
              }
              className="w-full h-10 accent-[#0B65C2] cursor-pointer"
            />
          </div>
        </div>

        <div className="space-y-2.5">
          <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
            <input
              type="checkbox"
              checked={draft.enableSpokenReminders}
              onChange={(e) =>
                setDraft({ ...draft, enableSpokenReminders: e.target.checked })
              }
              className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
            />
            <span>Enable spoken voice reminders (Browser SpeechSynthesis)</span>
          </label>

          <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
            <input
              type="checkbox"
              checked={draft.enableMotivationalMessages}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  enableMotivationalMessages: e.target.checked,
                })
              }
              className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
            />
            <span>
              Enable occasional motivational messages (never interrupts meetings)
            </span>
          </label>

          <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
            <input
              type="checkbox"
              checked={draft.enableDesktopNotifications}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  enableDesktopNotifications: e.target.checked,
                })
              }
              className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
            />
            <span>
              Enable browser desktop notifications (Current permission: {notifPerm})
            </span>
          </label>
        </div>
      </div>

      {/* 4. Footer Row */}
      <div className="pt-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              speakText(
                'Hello! This is your HuddlePilot spoken reminder.',
                draft.preferredLanguage,
                draft.voiceVolume
              );
              addToast({
                title: `Speaking reminder (${draft.preferredLanguage})`,
                variant: 'info',
              });
            }}
          >
            <Volume2 className="w-4 h-4" />
            <span>Test Spoken Reminder ({draft.preferredLanguage})</span>
          </Button>

          <Button type="button" variant="outline" onClick={handleRequestNotif}>
            <Bell className="w-4 h-4" />
            <span>Request Notification Permission</span>
          </Button>
        </div>

        <Button type="button" variant="primary" onClick={handleSave}>
          Save Settings
        </Button>
      </div>
    </Card>
  );
}
