'use client';

import React, { useState } from 'react';
import { addDays, format, parseISO, startOfWeek } from 'date-fns';
import { GripVertical } from 'lucide-react';
import { Task } from '@/lib/mock-data';
import { Card } from '@/components/ui/Card';
import { PriorityBadge } from '@/components/ui/Badge';

export function PlannerView({
  tasks,
  onMoveTaskDay,
}: {
  tasks: Task[];
  onMoveTaskDay: (taskId: string, newDateStr: string) => void;
}) {
  const [draggedTaskId, setDraggedTaskId] = useState<string | null>(null);

  // Use week of Nov 30 – Dec 6, 2026 if tasks are in that range, else current week
  const anchor = startOfWeek(new Date(2026, 10, 30), { weekStartsOn: 1 });
  const days = Array.from({ length: 7 }, (_, i) => addDays(anchor, i));

  return (
    <Card className="p-4 overflow-x-auto">
      <div className="grid grid-cols-7 gap-3 min-w-[920px]">
        {days.map((day) => {
          const dayKey = format(day, 'yyyy-MM-dd');
          const dayTasks = tasks.filter((t) => {
            try {
              return format(parseISO(t.deadline), 'yyyy-MM-dd') === dayKey;
            } catch {
              return false;
            }
          });

          return (
            <div
              key={dayKey}
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => {
                if (draggedTaskId) {
                  onMoveTaskDay(draggedTaskId, dayKey);
                  setDraggedTaskId(null);
                }
              }}
              className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-3 min-h-[420px] flex flex-col gap-2.5"
            >
              <div className="pb-2 border-b border-[#E2E8F0] flex items-center justify-between">
                <span className="text-[13px] font-semibold text-[#0F172A]">
                  {format(day, 'EEE, d MMM')}
                </span>
                <span className="text-[12px] text-[#64748B]">{dayTasks.length}</span>
              </div>

              {dayTasks.map((task) => {
                const minHeight = Math.max(74, Math.round(task.durationMinutes * 0.9));
                return (
                  <div
                    key={task.id}
                    draggable
                    onDragStart={() => setDraggedTaskId(task.id)}
                    style={{ minHeight: `${minHeight}px` }}
                    className="bg-white border border-[#E2E8F0] rounded-lg p-2.5 shadow-2xs cursor-grab active:cursor-grabbing flex flex-col justify-between gap-2 hover:border-[#0B65C2] transition-colors"
                  >
                    <div className="flex items-start gap-1.5">
                      <GripVertical className="w-3.5 h-3.5 text-[#94A3B8] shrink-0 mt-0.5" />
                      <p className="text-[13px] font-medium text-[#0F172A] leading-snug line-clamp-3">
                        {task.title}
                      </p>
                    </div>
                    <div className="flex items-center justify-between gap-1">
                      <span className="text-[11px] text-[#64748B]">
                        {task.durationMinutes} min
                      </span>
                      <PriorityBadge priority={task.priority} />
                    </div>
                  </div>
                );
              })}
            </div>
          );
        })}
      </div>
    </Card>
  );
}
