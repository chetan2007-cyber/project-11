'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Check } from 'lucide-react';
import { Task } from '@/lib/mock-data';
import { formatDeadlineShort } from '@/lib/format';
import { Card } from '@/components/ui/Card';
import { PriorityBadge } from '@/components/ui/Badge';

export function PriorityList({
  tasks,
  onComplete,
}: {
  tasks: Task[];
  onComplete: (id: string) => void;
}) {
  const [completingIds, setCompletingIds] = useState<Record<string, boolean>>({});

  const handleCheck = (id: string) => {
    setCompletingIds((prev) => ({ ...prev, [id]: true }));
    setTimeout(() => {
      onComplete(id);
      setCompletingIds((prev) => {
        const next = { ...prev };
        delete next[id];
        return next;
      });
    }, 280);
  };

  return (
    <Card className="flex flex-col">
      <div className="px-6 py-5 border-b border-[#E2E8F0] flex items-center justify-between">
        <h2 className="text-[18px] font-medium text-[#0F172A]">Today&apos;s priorities</h2>
        <Link
          href="/tasks"
          className="text-[14px] font-medium text-[#0B65C2] hover:underline"
        >
          All tasks
        </Link>
      </div>

      {tasks.length === 0 ? (
        <div className="px-6 py-12 text-center text-[15px] text-[#64748B]">
          No pending priorities. You&apos;re all caught up!
        </div>
      ) : (
        <div className="divide-y divide-[#E2E8F0]">
          {tasks.map((task) => {
            const isFading = !!completingIds[task.id];
            const isOverdue = new Date(task.deadline).getTime() < new Date().setHours(0, 0, 0, 0);

            return (
              <div
                key={task.id}
                className={`px-6 py-4 flex items-start justify-between gap-4 transition-opacity duration-300 ${
                  isFading ? 'opacity-30' : 'opacity-100'
                }`}
              >
                <div className="flex items-start gap-3.5 min-w-0">
                  <button
                    type="button"
                    onClick={() => handleCheck(task.id)}
                    aria-label={`Mark "${task.title}" complete`}
                    className={`mt-1 w-5 h-5 rounded-full border flex items-center justify-center shrink-0 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0B65C2] ${
                      isFading
                        ? 'bg-[#0B65C2] border-[#0B65C2] text-white'
                        : 'border-[#CBD5E1] hover:border-[#0B65C2]'
                    }`}
                  >
                    {isFading && <Check className="w-3 h-3" />}
                  </button>

                  <div className="min-w-0">
                    <p
                      className={`text-[14px] md:text-[15px] text-[#0F172A] leading-snug ${
                        isFading ? 'line-through text-[#64748B]' : ''
                      }`}
                    >
                      {task.title}
                    </p>
                    <p
                      className={`text-[12px] mt-1 ${
                        isOverdue ? 'text-[#C81E1E] font-medium' : 'text-[#64748B]'
                      }`}
                    >
                      {isOverdue
                        ? `Overdue since ${formatDeadlineShort(task.deadline)}`
                        : `Due ${formatDeadlineShort(task.deadline)}`}
                    </p>
                  </div>
                </div>

                <PriorityBadge priority={task.priority} />
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}
