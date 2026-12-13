'use client';

import React from 'react';
import { CalendarPlus, Check, GitBranch, Trash2 } from 'lucide-react';
import { Task, TaskStatus, TeamMember } from '@/lib/mock-data';
import { formatDeadlineShort } from '@/lib/format';
import { PriorityBadge } from '@/components/ui/Badge';

export function TaskRow({
  task,
  assignee,
  isOverdue,
  onToggleComplete,
  onStatusChange,
  onSyncCalendar,
  onDelete,
}: {
  task: Task;
  assignee?: TeamMember;
  isOverdue: boolean;
  onToggleComplete: (task: Task) => void;
  onStatusChange: (task: Task, status: TaskStatus) => void;
  onSyncCalendar: (task: Task) => void;
  onDelete: (task: Task) => void;
}) {
  const isCompleted = task.status === 'completed';

  return (
    <tr className="border-t border-[#E2E8F0] hover:bg-slate-50/70 transition-colors">
      {/* TASK */}
      <td className="px-5 py-4 align-top max-w-[460px]">
        <div className="flex items-start gap-3">
          <button
            type="button"
            onClick={() => onToggleComplete(task)}
            aria-label={`Toggle completion for "${task.title}"`}
            className={`mt-1 w-5 h-5 rounded-full border flex items-center justify-center shrink-0 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0B65C2] ${
              isCompleted
                ? 'bg-[#0B65C2] border-[#0B65C2] text-white'
                : 'border-[#CBD5E1] hover:border-[#0B65C2]'
            }`}
          >
            {isCompleted && <Check className="w-3 h-3" />}
          </button>

          <div className="min-w-0">
            <p
              className={`text-[14px] md:text-[15px] leading-snug line-clamp-3 ${
                isCompleted ? 'line-through text-[#64748B]' : 'text-[#0F172A]'
              }`}
            >
              {task.title}
            </p>
            <p className="text-[13px] text-[#64748B] mt-1">
              From: {task.fromMeeting}
            </p>
            {task.dependsOn && (
              <p className="text-[13px] text-[#EA580C] mt-1 flex items-center gap-1.5 truncate max-w-[380px]">
                <GitBranch className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">Depends on: {task.dependsOn}</span>
              </p>
            )}
          </div>
        </div>
      </td>

      {/* ASSIGNED TO */}
      <td className="px-4 py-4 align-top whitespace-nowrap text-[14px] text-[#0F172A]">
        {assignee?.name || 'Unassigned'}
      </td>

      {/* DEADLINE */}
      <td className="px-4 py-4 align-top whitespace-nowrap">
        <div
          className={`text-[14px] font-medium ${
            isOverdue && !isCompleted ? 'text-[#C81E1E]' : 'text-[#0F172A]'
          }`}
        >
          {formatDeadlineShort(task.deadline)}
        </div>
        <div className="text-[13px] text-[#64748B] mt-0.5">
          {task.durationMinutes} min
        </div>
      </td>

      {/* PRIORITY */}
      <td className="px-4 py-4 align-top whitespace-nowrap">
        <PriorityBadge priority={task.priority} />
      </td>

      {/* STATUS */}
      <td className="px-4 py-4 align-top whitespace-nowrap">
        <select
          aria-label={`Status for ${task.title}`}
          value={task.status}
          onChange={(e) => onStatusChange(task, e.target.value as TaskStatus)}
          className="w-[190px] h-9 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] text-[#0F172A] cursor-pointer focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
        >
          <option value="pending">Pending</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
        </select>
      </td>

      {/* ACTIONS */}
      <td className="px-5 py-4 align-top whitespace-nowrap">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onSyncCalendar(task)}
            title={
              task.calendarSynced ? 'Synced to Calendar' : 'Sync deadline to Calendar'
            }
            aria-label="Sync task to calendar"
            className={`p-2 rounded-lg border border-transparent hover:bg-slate-100 transition-colors cursor-pointer ${
              task.calendarSynced ? 'text-[#047857]' : 'text-[#64748B]'
            }`}
          >
            <CalendarPlus className="w-4 h-4" />
          </button>

          <button
            type="button"
            onClick={() => onDelete(task)}
            title="Delete task"
            aria-label="Delete task"
            className="p-2 rounded-lg text-[#64748B] hover:text-[#C81E1E] hover:bg-red-50 transition-colors cursor-pointer"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </td>
    </tr>
  );
}
