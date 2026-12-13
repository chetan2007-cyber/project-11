'use client';

import React, { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import {
  Calendar,
  CircleCheck,
  Clock,
  Mic,
  Sparkles,
  TriangleAlert,
} from 'lucide-react';
import { addDays, format, isSameDay, parseISO, startOfDay } from 'date-fns';
import { useHuddleStore } from '@/lib/store';
import { formatDeadlineShort, getTimeGreeting } from '@/lib/format';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { PriorityBadge } from '@/components/ui/Badge';
import { Skeleton } from '@/components/ui/Skeleton';
import { StatCard } from '@/components/dashboard/StatCard';
import { PriorityList } from '@/components/dashboard/PriorityList';
import { TalkCard } from '@/components/dashboard/TalkCard';
import { RecentMeetings } from '@/components/dashboard/RecentMeetings';

const PRIORITY_RANK: Record<string, number> = {
  High: 0,
  Medium: 1,
  Low: 2,
};

export default function DashboardPage() {
  const personaId = useHuddleStore((s) => s.personaId);
  const team = useHuddleStore((s) => s.team);
  const tasks = useHuddleStore((s) => s.tasks);
  const meetings = useHuddleStore((s) => s.meetings);
  const events = useHuddleStore((s) => s.events);
  const updateTask = useHuddleStore((s) => s.updateTask);
  const addToast = useHuddleStore((s) => s.addToast);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const id = setTimeout(() => setLoading(false), 380);
    return () => clearTimeout(id);
  }, []);

  const activePersona = team.find((m) => m.id === personaId) || team[0];
  const firstName = activePersona.name.split(' ')[0];
  const greeting = getTimeGreeting();

  const stats = useMemo(() => {
    const now = new Date();
    const todayStart = startOfDay(now);
    const sevenDaysOut = addDays(todayStart, 7);

    const myTasks = tasks.filter((t) => t.assigneeId === personaId);
    const dueToday = myTasks.filter(
      (t) => t.status !== 'completed' && isSameDay(parseISO(t.deadline), now)
    ).length;

    const overdue = myTasks.filter(
      (t) => t.status !== 'completed' && parseISO(t.deadline) < todayStart
    ).length;

    // Sprint/active tasks excluding pre-completed historical ones so Rahul starts at 0 of 9 (0%)
    const sprintTasks = myTasks.filter(
      (t) => !['t-10', 't-11', 't-p10'].includes(t.id)
    );
    const sprintCompleted = sprintTasks.filter((t) => t.status === 'completed').length;
    const sprintTotal = sprintTasks.length;
    const pct = sprintTotal > 0 ? Math.round((sprintCompleted / sprintTotal) * 100) : 0;

    const upcomingTasks = myTasks
      .filter((t) => {
        if (t.status === 'completed') return false;
        const d = parseISO(t.deadline);
        return d >= todayStart && d <= sevenDaysOut;
      })
      .sort((a, b) => a.deadline.localeCompare(b.deadline));

    const priorityTasks = myTasks
      .filter((t) => t.status !== 'completed')
      .sort((a, b) => {
        const pDiff = (PRIORITY_RANK[a.priority] ?? 9) - (PRIORITY_RANK[b.priority] ?? 9);
        if (pDiff !== 0) return pDiff;
        return a.deadline.localeCompare(b.deadline);
      })
      .slice(0, 5);

    const todayStr = format(now, 'yyyy-MM-dd');
    const nowHHmm = format(now, 'HH:mm');
    const nextMeeting = events
      .filter((e) => e.date > todayStr || (e.date === todayStr && e.startTime >= nowHHmm))
      .sort((a, b) => `${a.date}T${a.startTime}`.localeCompare(`${b.date}T${b.startTime}`))[0];

    return {
      dueToday,
      overdue,
      pct,
      sprintCompleted,
      sprintTotal,
      upcomingTasks,
      priorityTasks,
      nextMeeting,
    };
  }, [tasks, events, personaId]);

  const handleCompleteTask = (id: string) => {
    updateTask(id, { status: 'completed' });
    addToast({
      title: 'Task marked completed',
      variant: 'success',
    });
  };

  return (
    <div className="space-y-7">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
            {greeting}, {firstName}
          </h1>
          <p className="text-[15px] text-[#64748B] mt-0.5">
            Here&apos;s what needs your attention today.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link href="/assistant">
            <Button variant="outline">
              <Sparkles className="w-4 h-4 text-[#0B65C2]" />
              <span>Ask Assistant</span>
            </Button>
          </Link>
          <Link href="/meetings">
            <Button variant="primary">
              <Mic className="w-4 h-4" />
              <span>Record Meeting</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-[118px] w-full rounded-xl" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          <StatCard
            label="Due today"
            value={stats.dueToday}
            subtext="tasks"
            icon={Clock}
          />
          <StatCard
            label="Overdue"
            value={stats.overdue}
            subtext="needs attention"
            icon={TriangleAlert}
            danger={stats.overdue > 0}
          />
          <StatCard
            label="This week"
            value={`${stats.pct}%`}
            subtext={`${stats.sprintCompleted} of ${stats.sprintTotal} completed`}
            icon={CircleCheck}
          />
          <StatCard
            label="Next meeting"
            value={stats.nextMeeting ? stats.nextMeeting.startTime : '—'}
            subtext={
              stats.nextMeeting
                ? stats.nextMeeting.title
                : 'Nothing scheduled'
            }
            icon={Calendar}
          />
        </div>
      )}

      {/* Row 2: Today's priorities + Talk to HuddlePilot */}
      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-[1.78fr_1fr] gap-6">
          <Skeleton className="h-[420px] w-full rounded-xl" />
          <Skeleton className="h-[420px] w-full rounded-xl" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-[1.78fr_1fr] gap-6 items-stretch">
          <PriorityList
            tasks={stats.priorityTasks}
            onComplete={handleCompleteTask}
          />
          <TalkCard />
        </div>
      )}

      {/* Row 3: Upcoming deadlines + Recent meetings */}
      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Skeleton className="h-[260px] w-full rounded-xl" />
          <Skeleton className="h-[260px] w-full rounded-xl" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="flex flex-col">
            <div className="px-6 py-5 border-b border-[#E2E8F0] flex items-center justify-between">
              <h2 className="text-[18px] font-medium text-[#0F172A]">
                Upcoming deadlines
              </h2>
              <span className="text-[14px] text-[#64748B]">Next 7 days</span>
            </div>
            {stats.upcomingTasks.length === 0 ? (
              <div className="px-6 py-12 text-center text-[15px] text-[#64748B]">
                No deadlines in the next 7 days.
              </div>
            ) : (
              <div className="divide-y divide-[#E2E8F0]">
                {stats.upcomingTasks.map((t) => (
                  <div
                    key={t.id}
                    className="px-6 py-4 flex items-center justify-between gap-4"
                  >
                    <div className="min-w-0">
                      <p className="text-[15px] font-medium text-[#0F172A] truncate">
                        {t.title}
                      </p>
                      <p className="text-[13px] text-[#64748B] mt-0.5">
                        Due {formatDeadlineShort(t.deadline)}
                      </p>
                    </div>
                    <PriorityBadge priority={t.priority} />
                  </div>
                ))}
              </div>
            )}
          </Card>

          <RecentMeetings meetings={meetings} />
        </div>
      )}
    </div>
  );
}
