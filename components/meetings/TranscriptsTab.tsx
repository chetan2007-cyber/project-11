'use client';

import React from 'react';
import { Check, CheckCheck, FileText, Sparkles, Trash2 } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { formatDeadlineShort, formatMeetingDate } from '@/lib/format';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { MeetingStatusBadge } from '@/components/ui/Badge';
import { TaskPriority } from '@/lib/mock-data';

const SPEAKER_COLORS = [
  'bg-blue-50 text-blue-700 border-blue-200',
  'bg-emerald-50 text-emerald-700 border-emerald-200',
  'bg-purple-50 text-purple-700 border-purple-200',
  'bg-amber-50 text-amber-700 border-amber-200',
];

export function TranscriptsTab({
  selectedMeetingId,
  onSelectMeeting,
}: {
  selectedMeetingId: string;
  onSelectMeeting: (id: string) => void;
}) {
  const meetings = useHuddleStore((s) => s.meetings);
  const team = useHuddleStore((s) => s.team);
  const updateExtractedTask = useHuddleStore((s) => s.updateExtractedTask);
  const confirmExtractedTask = useHuddleStore((s) => s.confirmExtractedTask);
  const discardExtractedTask = useHuddleStore((s) => s.discardExtractedTask);
  const confirmAllMeetingTasks = useHuddleStore((s) => s.confirmAllMeetingTasks);
  const addToast = useHuddleStore((s) => s.addToast);

  const selected =
    meetings.find((m) => m.id === selectedMeetingId) || meetings[0];

  const resolveSpeaker = (speakerLabel: string) => {
    const idx = team.findIndex((m) =>
      m.aliases.some((a) => a.toLowerCase() === speakerLabel.toLowerCase())
    );
    if (idx >= 0) {
      return { name: team[idx].name, color: SPEAKER_COLORS[idx % SPEAKER_COLORS.length] };
    }
    return { name: speakerLabel, color: SPEAKER_COLORS[0] };
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-6 items-start">
      {/* Left meeting list */}
      <Card className="divide-y divide-[#E2E8F0] overflow-hidden">
        <div className="px-4 py-3.5 bg-[#F8FAFC] border-b border-[#E2E8F0]">
          <h3 className="text-[14px] font-semibold text-[#0F172A]">
            Meetings ({meetings.length})
          </h3>
        </div>
        {meetings.map((m) => {
          const active = m.id === selected?.id;
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => onSelectMeeting(m.id)}
              className={`w-full text-left px-4 py-3.5 transition-colors cursor-pointer flex items-start justify-between gap-3 ${
                active ? 'bg-[#EFF6FF]' : 'hover:bg-slate-50'
              }`}
            >
              <div className="min-w-0">
                <div className="text-[14px] font-medium text-[#0F172A] truncate">
                  {m.title}
                </div>
                <div className="text-[12px] text-[#64748B] mt-0.5">
                  {formatMeetingDate(m.date)} · {m.tasksExtractedCount} tasks
                </div>
              </div>
              <MeetingStatusBadge status={m.status} />
            </button>
          );
        })}
      </Card>

      {/* Right detail panel */}
      {selected && (
        <div className="space-y-6">
          {/* AI Summary */}
          <Card className="p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-[#0B65C2]" />
                <h2 className="text-[18px] font-medium text-[#0F172A]">
                  {selected.title}
                </h2>
              </div>
              <MeetingStatusBadge status={selected.status} />
            </div>
            <p className="text-[13px] text-[#64748B] mb-3">
              {formatMeetingDate(selected.date)} · {selected.language}
            </p>
            <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-4">
              <div className="text-[12px] font-semibold uppercase tracking-wide text-[#64748B] mb-1">
                AI Summary
              </div>
              <p className="text-[15px] text-[#0F172A] leading-relaxed">
                {selected.summary}
              </p>
            </div>
          </Card>

          {/* Diarized Transcript */}
          <Card className="p-6">
            <div className="flex items-center gap-2 mb-4">
              <FileText className="w-5 h-5 text-[#64748B]" />
              <h3 className="text-[17px] font-medium text-[#0F172A]">
                Diarized Transcript
              </h3>
            </div>
            <div className="space-y-3.5">
              {selected.transcript.map((line) => {
                const sp = resolveSpeaker(line.speaker);
                return (
                  <div key={line.id} className="flex items-start gap-3">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-[12px] font-medium border shrink-0 mt-0.5 ${sp.color}`}
                    >
                      {sp.name}
                    </span>
                    <div className="min-w-0 flex-1">
                      <span className="text-[12px] font-mono text-[#64748B] mr-2">
                        {line.timestamp}
                      </span>
                      <span className="text-[15px] text-[#0F172A] leading-relaxed">
                        {line.text}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Extracted Tasks */}
          <Card className="p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h3 className="text-[17px] font-medium text-[#0F172A]">
                Extracted Tasks ({selected.extractedTasks.length})
              </h3>
              {selected.extractedTasks.some((t) => t.status === 'pending') && (
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => {
                    confirmAllMeetingTasks(selected.id);
                    addToast({
                      title: 'All extracted tasks confirmed',
                      description: 'Added to My Tasks.',
                      variant: 'success',
                    });
                  }}
                >
                  <CheckCheck className="w-4 h-4" />
                  <span>Confirm all tasks</span>
                </Button>
              )}
            </div>

            {selected.extractedTasks.length === 0 ? (
              <p className="text-[14px] text-[#64748B] py-4">
                No action items were extracted from this meeting.
              </p>
            ) : (
              <div className="space-y-3">
                {selected.extractedTasks.map((et) => (
                  <div
                    key={et.id}
                    className={`p-4 rounded-xl border ${
                      et.status === 'discarded'
                        ? 'border-[#E2E8F0] bg-slate-50 opacity-50'
                        : et.status === 'confirmed'
                        ? 'border-emerald-200 bg-emerald-50/40'
                        : 'border-[#E2E8F0] bg-white'
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center gap-3">
                      <input
                        type="text"
                        value={et.title}
                        disabled={et.status !== 'pending'}
                        onChange={(e) =>
                          updateExtractedTask(selected.id, et.id, {
                            title: e.target.value,
                          })
                        }
                        className="flex-1 h-9 px-3 rounded-lg border border-[#E2E8F0] text-[14px] text-[#0F172A] bg-white disabled:bg-transparent disabled:border-transparent"
                      />

                      <div className="flex flex-wrap items-center gap-2">
                        <select
                          aria-label="Assignee"
                          value={et.assigneeId}
                          disabled={et.status !== 'pending'}
                          onChange={(e) =>
                            updateExtractedTask(selected.id, et.id, {
                              assigneeId: e.target.value,
                            })
                          }
                          className="h-9 px-2.5 rounded-lg border border-[#E2E8F0] bg-white text-[13px] text-[#0F172A]"
                        >
                          {team.map((m) => (
                            <option key={m.id} value={m.id}>
                              {m.name}
                            </option>
                          ))}
                        </select>

                        <span className="text-[13px] text-[#64748B] px-2">
                          {formatDeadlineShort(et.deadline)}
                        </span>

                        <select
                          aria-label="Priority"
                          value={et.priority}
                          disabled={et.status !== 'pending'}
                          onChange={(e) =>
                            updateExtractedTask(selected.id, et.id, {
                              priority: e.target.value as TaskPriority,
                            })
                          }
                          className="h-9 px-2.5 rounded-lg border border-[#E2E8F0] bg-white text-[13px] text-[#0F172A]"
                        >
                          <option value="High">High</option>
                          <option value="Medium">Medium</option>
                          <option value="Low">Low</option>
                        </select>

                        {et.status === 'pending' ? (
                          <>
                            <Button
                              variant="primary"
                              size="sm"
                              onClick={() => {
                                confirmExtractedTask(selected.id, et.id);
                                addToast({
                                  title: 'Task confirmed',
                                  variant: 'success',
                                });
                              }}
                            >
                              <Check className="w-3.5 h-3.5" />
                              <span>Confirm</span>
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                discardExtractedTask(selected.id, et.id);
                                addToast({
                                  title: 'Task discarded',
                                  variant: 'info',
                                });
                              }}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                              <span>Discard</span>
                            </Button>
                          </>
                        ) : (
                          <span className="text-[12px] font-semibold uppercase tracking-wide px-2.5 py-1 rounded-md bg-white border border-[#E2E8F0] text-[#475569]">
                            {et.status}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
