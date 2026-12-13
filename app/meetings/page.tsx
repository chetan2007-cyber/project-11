'use client';

import React, { Suspense, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { CalendarDays, FileText, Mic } from 'lucide-react';
import { UnderlineTabs } from '@/components/ui/Tabs';
import { RecordTab } from '@/components/meetings/RecordTab';
import { TranscriptsTab } from '@/components/meetings/TranscriptsTab';
import { ScheduleTab } from '@/components/meetings/ScheduleTab';

function MeetingsContent() {
  const searchParams = useSearchParams();
  const initialTab = searchParams.get('tab') || 'record';
  const initialId = searchParams.get('id') || 'm-1';

  const [activeTab, setActiveTab] = useState(
    ['record', 'transcripts', 'schedule'].includes(initialTab)
      ? initialTab
      : 'record'
  );
  const [selectedMeetingId, setSelectedMeetingId] = useState(initialId);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
          Meetings
        </h1>
        <p className="text-[15px] text-[#64748B] mt-0.5">
          Record or upload a meeting, review the transcript and AI summary, and confirm extracted tasks.
        </p>
      </div>

      <UnderlineTabs
        tabs={[
          { id: 'record', label: 'Record', icon: Mic },
          { id: 'transcripts', label: 'Transcripts & Tasks', icon: FileText },
          { id: 'schedule', label: 'Schedule', icon: CalendarDays },
        ]}
        activeTab={activeTab}
        onChange={setActiveTab}
      />

      {activeTab === 'record' && (
        <RecordTab
          onMeetingCreated={(id) => {
            setSelectedMeetingId(id);
            setActiveTab('transcripts');
          }}
        />
      )}
      {activeTab === 'transcripts' && (
        <TranscriptsTab
          selectedMeetingId={selectedMeetingId}
          onSelectMeeting={setSelectedMeetingId}
        />
      )}
      {activeTab === 'schedule' && <ScheduleTab />}
    </div>
  );
}

export default function MeetingsPage() {
  return (
    <Suspense fallback={<div className="h-96 animate-pulse bg-slate-100 rounded-xl" />}>
      <MeetingsContent />
    </Suspense>
  );
}
