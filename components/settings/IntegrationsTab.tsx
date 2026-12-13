'use client';

import React, { useState } from 'react';
import { CalendarDays, Loader2, Sheet } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import {
  connectGoogleAccount,
  syncDeadlinesToCalendar,
  syncGoogleSheetTracker,
} from '@/lib/mock-api';
import { getGoogleConnectUrl } from '@/lib/api/notifications';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

export function IntegrationsTab() {
  const settings = useHuddleStore((s) => s.settings);
  const tasks = useHuddleStore((s) => s.tasks);
  const updateSettings = useHuddleStore((s) => s.updateSettings);
  const addToast = useHuddleStore((s) => s.addToast);

  const [syncingSheet, setSyncingSheet] = useState(false);
  const [syncingCal, setSyncingCal] = useState(false);
  const [connecting, setConnecting] = useState(false);

  const handleSyncSheet = async () => {
    setSyncingSheet(true);
    const res = await syncGoogleSheetTracker();
    setSyncingSheet(false);
    addToast({
      title: 'Google Sheet Tracker updated',
      description: `${res.updatedRows} task rows synced.`,
      variant: 'success',
    });
  };

  const handleSyncCalendar = async () => {
    setSyncingCal(true);
    const res = await syncDeadlinesToCalendar(tasks.length);
    setSyncingCal(false);
    addToast({
      title: 'Task deadlines synced to Calendar',
      description: `${res.syncedCount} deadlines checked.`,
      variant: 'success',
    });
  };

  const handleConnectGoogle = async () => {
    setConnecting(true);
    try {
      if (useHuddleStore.getState().isAuthenticated) {
        const res = await getGoogleConnectUrl();
        window.open(res.authorization_url, '_blank', 'noopener,noreferrer');
        addToast({
          title: 'Google OAuth opened',
          description: 'Complete authorization in the opened tab.',
          variant: 'info',
        });
        return;
      }
      const res = await connectGoogleAccount(settings.googleAccountEmail);
      updateSettings({ googleAccountConnected: true });
      addToast({
        title: 'Google account connected (Demo)',
        description: `Connected as ${res.email}`,
        variant: 'success',
      });
    } catch (err) {
      addToast({
        title: 'Google OAuth unavailable',
        description: err instanceof Error ? err.message : 'Configure GOOGLE_CLIENT_ID in backend/.env',
        variant: 'warning',
      });
    } finally {
      setConnecting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Connected Services */}
      <Card className="p-6 md:p-7 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-[18px] font-semibold text-[#0F172A]">
            Connected Services
          </h3>
          <span className="inline-flex items-center px-3 py-1 rounded-full text-[13px] font-medium bg-[#ECFDF5] text-[#047857]">
            Service Account Active
          </span>
        </div>

        <ul className="space-y-2.5 text-[15px] text-[#0F172A] list-disc pl-5">
          <li>
            Google Calendar:{' '}
            <strong className="font-semibold">
              Connected via Service Account (huddlepilot-workspace@huddlepilot.iam.gserviceaccount.com)
            </strong>
          </li>
          <li>
            Google Docs (Drive Folder): <strong className="font-semibold">Connected</strong>
          </li>
          <li>
            Google Sheets: <strong className="font-semibold">Connected</strong>
          </li>
          <li>
            Database:{' '}
            <strong className="font-semibold">Demo Mode (Local JSON Persistence)</strong>
          </li>
          <li>
            Speech-to-Text:{' '}
            <strong className="font-semibold">Deepgram Nova-3 Diarized STT Connected</strong>
          </li>
          <li>
            AI Analyzer: <strong className="font-semibold">GEMINI Connected</strong>
          </li>
        </ul>

        <div className="border-t border-[#E2E8F0] pt-5 flex flex-wrap items-center gap-3">
          <Button
            variant="outline"
            disabled={syncingSheet}
            onClick={handleSyncSheet}
          >
            {syncingSheet ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sheet className="w-4 h-4 text-[#047857]" />
            )}
            <span>Update Google Sheet Tracker</span>
          </Button>

          <Button
            variant="outline"
            disabled={syncingCal}
            onClick={handleSyncCalendar}
          >
            {syncingCal ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <CalendarDays className="w-4 h-4 text-[#0B65C2]" />
            )}
            <span>Sync Task Deadlines to Calendar</span>
          </Button>
        </div>
      </Card>

      {/* Google Calendar Account */}
      <Card className="p-6 md:p-7 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-[18px] font-semibold text-[#0F172A]">
            Google Calendar Account
          </h3>
          {settings.googleAccountConnected ? (
            <span className="inline-flex items-center px-3 py-1 rounded-full text-[13px] font-medium bg-[#ECFDF5] text-[#047857]">
              Connected as {settings.googleAccountEmail}
            </span>
          ) : (
            <span className="inline-flex items-center px-3 py-1 rounded-full text-[13px] font-medium bg-slate-100 text-[#475569]">
              Shared calendar · no invitations
            </span>
          )}
        </div>

        <p className="text-[15px] text-[#64748B] leading-relaxed max-w-3xl">
          Connect your own Google account so HuddlePilot can create follow-up meetings in your calendar and email Google Calendar invitations to participants. A service account can create events but cannot send invitations.
        </p>

        <div>
          <Button
            variant="primary"
            disabled={connecting || settings.googleAccountConnected}
            onClick={handleConnectGoogle}
          >
            {connecting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Connecting…</span>
              </>
            ) : settings.googleAccountConnected ? (
              'Google Account Connected'
            ) : (
              'Connect Google account'
            )}
          </Button>
        </div>
      </Card>
    </div>
  );
}
