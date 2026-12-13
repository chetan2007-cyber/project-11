'use client';

import React from 'react';
import { isSameDay, isThisWeek, parseISO, startOfDay } from 'date-fns';
import { Task, TaskStatus, TeamMember } from '@/lib/mock-data';
import { Card } from '@/components/ui/Card';
import { TaskRow } from './TaskRow';

interface TaskGroup {
  key: string;
  label: string;
  danger?: boolean;
  items: Task[];
}

export function TaskTable({
  tasks,
  team,
  onToggleComplete,
  onStatusChange,
  onSyncCalendar,
  onDelete,
}: {
  tasks: Task[];
  team: TeamMember[];
  onToggleComplete: (task: Task) => void;
  onStatusChange: (task: Task, status: TaskStatus) => void;
  onSyncCalendar: (task: Task) => void;
  onDelete: (task: Task) => void;
}) {
  const now = new Date();
  const todayStart = startOfDay(now);

  const overdueItems: Task[] = [];
  const todayItems: Task[] = [];
  const weekItems: Task[] = [];
  const laterItems: Task[] = [];
  const completedItems: Task[] = [];

  for (const t of tasks) {
    if (t.status === 'completed') {
      completedItems.push(t);
      continue;
    }
    const d = parseISO(t.deadline);
    if (d < todayStart) {
      overdueItems.push(t);
    } else if (isSameDay(d, now)) {
      todayItems.push(t);
    } else if (isThisWeek(d, { weekStartsOn: 1 })) {
      weekItems.push(t);
    } else {
      laterItems.push(t);
    }
  }

  const groups: TaskGroup[] = [
    { key: 'overdue', label: 'Overdue', danger: true, items: overdueItems },
    { key: 'today', label: 'Today', items: todayItems },
    { key: 'week', label: 'This week', items: weekItems },
    { key: 'later', label: 'Later', items: laterItems },
    { key: 'completed', label: 'Completed', items: completedItems },
  ].filter((g) => g.items.length > 0);

  return (
    <Card className="overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[13px] md:text-[14px] font-semibold uppercase tracking-wide text-[#64748B]">
              <th className="px-5 py-3.5">Task</th>
              <th className="px-4 py-3.5">Assigned To</th>
              <th className="px-4 py-3.5">Deadline</th>
              <th className="px-4 py-3.5">Priority</th>
              <th className="px-4 py-3.5">Status</th>
              <th className="px-5 py-3.5">Actions</th>
            </tr>
          </thead>

          <tbody>
            {groups.length === 0 ? (
              <tr>
                <td
                  colSpan={6}
                  className="px-6 py-12 text-center text-[15px] text-[#64748B]"
                >
                  No tasks match this filter.
                </td>
              </tr>
            ) : (
              groups.map((group) => (
                <React.Fragment key={group.key}>
                  <tr className="bg-[#F8FAFC]/70 border-t border-[#E2E8F0]">
                    <td colSpan={6} className="px-5 py-2.5">
                      <span
                        className={`text-[14px] font-semibold ${
                          group.danger ? 'text-[#C81E1E]' : 'text-[#0F172A]'
                        }`}
                      >
                        {group.label}
                      </span>{' '}
                      <span className="text-[13px] font-medium text-[#64748B] ml-1">
                        {group.items.length}
                      </span>
                    </td>
                  </tr>

                  {group.items.map((task) => {
                    const assignee = team.find((m) => m.id === task.assigneeId);
                    return (
                      <TaskRow
                        key={task.id}
                        task={task}
                        assignee={assignee}
                        isOverdue={group.key === 'overdue'}
                        onToggleComplete={onToggleComplete}
                        onStatusChange={onStatusChange}
                        onSyncCalendar={onSyncCalendar}
                        onDelete={onDelete}
                      />
                    );
                  })}
                </React.Fragment>
              ))
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
