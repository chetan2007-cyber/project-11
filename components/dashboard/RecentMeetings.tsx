'use client';

import React from 'react';
import Link from 'next/link';
import { FileText } from 'lucide-react';
import { Meeting } from '@/lib/mock-data';
import { formatMeetingDate } from '@/lib/format';
import { Card } from '@/components/ui/Card';
import { MeetingStatusBadge } from '@/components/ui/Badge';

export function RecentMeetings({ meetings }: { meetings: Meeting[] }) {
  return (
    <Card className="flex flex-col">
      <div className="px-6 py-5 border-b border-[#E2E8F0] flex items-center justify-between">
        <h2 className="text-[18px] font-medium text-[#0F172A]">Recent meetings</h2>
        <Link
          href="/meetings?tab=transcripts"
          className="text-[14px] font-medium text-[#0B65C2] hover:underline"
        >
          All meetings
        </Link>
      </div>

      <div className="divide-y divide-[#E2E8F0]">
        {meetings.slice(0, 4).map((meeting) => (
          <Link
            key={meeting.id}
            href={`/meetings?tab=transcripts&id=${meeting.id}`}
            className="px-6 py-4 flex items-center justify-between gap-4 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3.5 min-w-0">
              <div className="w-9 h-9 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] flex items-center justify-center shrink-0">
                <FileText className="w-4 h-4 text-[#64748B]" />
              </div>
              <div className="min-w-0">
                <p className="text-[15px] font-medium text-[#0F172A] truncate">
                  {meeting.title}
                </p>
                <p className="text-[13px] text-[#64748B] mt-0.5">
                  {formatMeetingDate(meeting.date)} · {meeting.tasksExtractedCount}{' '}
                  {meeting.tasksExtractedCount === 1 ? 'task' : 'tasks'} extracted
                </p>
              </div>
            </div>

            <MeetingStatusBadge status={meeting.status} />
          </Link>
        ))}
      </div>
    </Card>
  );
}
