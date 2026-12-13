'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Plus } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Task, TaskStatus } from '@/lib/mock-data';
import { Button } from '@/components/ui/Button';
import { Segmented } from '@/components/ui/Segmented';
import { Skeleton } from '@/components/ui/Skeleton';
import { TaskTable } from '@/components/tasks/TaskTable';
import { NewTaskModal } from '@/components/tasks/NewTaskModal';
import { PlannerView } from '@/components/tasks/PlannerView';

type FilterType = 'all' | 'pending' | 'in_progress' | 'completed';

export default function TasksPage() {
  const personaId = useHuddleStore((s) => s.personaId);
  const team = useHuddleStore((s) => s.team);
  const tasks = useHuddleStore((s) => s.tasks);
  const updateTask = useHuddleStore((s) => s.updateTask);
  const deleteTask = useHuddleStore((s) => s.deleteTask);
  const restoreTask = useHuddleStore((s) => s.restoreTask);
  const addEvent = useHuddleStore((s) => s.addEvent);
  const addToast = useHuddleStore((s) => s.addToast);

  const [view, setView] = useState<'list' | 'planner'>('list');
  const [filter, setFilter] = useState<FilterType>('all');
  const [modalOpen, setModalOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const id = setTimeout(() => setLoading(false), 380);
    return () => clearTimeout(id);
  }, []);

  const activePersona = team.find((m) => m.id === personaId) || team[0];

  const myTasks = useMemo(
    () => tasks.filter((t) => t.assigneeId === personaId),
    [tasks, personaId]
  );

  const counts = useMemo(
    () => ({
      all: myTasks.length,
      pending: myTasks.filter((t) => t.status === 'pending').length,
      in_progress: myTasks.filter((t) => t.status === 'in_progress').length,
      completed: myTasks.filter((t) => t.status === 'completed').length,
    }),
    [myTasks]
  );

  const filteredTasks = useMemo(() => {
    if (filter === 'all') return myTasks;
    return myTasks.filter((t) => t.status === filter);
  }, [myTasks, filter]);

  const handleToggleComplete = (task: Task) => {
    const next: TaskStatus = task.status === 'completed' ? 'pending' : 'completed';
    updateTask(task.id, { status: next });
    addToast({
      title: next === 'completed' ? 'Task completed' : 'Task reopened',
      variant: 'success',
    });
  };

  const handleStatusChange = (task: Task, status: TaskStatus) => {
    updateTask(task.id, { status });
    addToast({
      title: 'Status updated',
      variant: 'info',
    });
  };

  const handleSyncCalendar = (task: Task) => {
    if (task.calendarSynced) {
      addToast({ title: 'Already synced to Calendar', variant: 'info' });
      return;
    }
    updateTask(task.id, { calendarSynced: true });
    addEvent({
      title: `Deadline: ${task.title.slice(0, 32)}`,
      date: task.deadline.slice(0, 10),
      startTime: '15:00',
      endTime: '16:00',
      source: 'google',
      status: 'Confirmed',
      attendees: [activePersona.name],
      location: 'HuddlePilot Tracker',
    });
    addToast({
      title: 'Synced to Calendar',
      description: task.title,
      variant: 'success',
    });
  };

  const handleDelete = (task: Task) => {
    const removed = deleteTask(task.id);
    if (!removed) return;
    addToast({
      title: 'Task deleted',
      description: removed.title,
      variant: 'warning',
      actionLabel: 'Undo',
      onAction: () => {
        restoreTask(removed);
        addToast({ title: 'Task restored', variant: 'info' });
      },
    });
  };

  const handleMoveTaskDay = (taskId: string, newDateStr: string) => {
    const t = tasks.find((item) => item.id === taskId);
    if (!t) return;
    const timePart = t.deadline.includes('T') ? t.deadline.split('T')[1] : '17:00:00+05:30';
    updateTask(taskId, { deadline: `${newDateStr}T${timePart}` });
    addToast({
      title: 'Task rescheduled',
      description: `Moved to ${newDateStr}`,
      variant: 'success',
    });
  };

  const filterPills: { id: FilterType; label: string; count: number }[] = [
    { id: 'all', label: 'All', count: counts.all },
    { id: 'pending', label: 'Pending', count: counts.pending },
    { id: 'in_progress', label: 'In Progress', count: counts.in_progress },
    { id: 'completed', label: 'Completed', count: counts.completed },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
            My Tasks
          </h1>
          <p className="text-[15px] text-[#64748B] mt-0.5">
            Tasks assigned to {activePersona.name}, grouped by deadline.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Segmented
            value={view}
            onChange={setView}
            options={[
              { value: 'list', label: 'List' },
              { value: 'planner', label: 'Planner' },
            ]}
          />
          <Button variant="primary" onClick={() => setModalOpen(true)}>
            <Plus className="w-4 h-4" />
            <span>New Task</span>
          </Button>
        </div>
      </div>

      {/* Filter pills inside one bordered rounded container */}
      <div className="inline-flex flex-wrap items-center bg-white border border-[#E2E8F0] rounded-xl p-1 gap-1">
        {filterPills.map((pill) => {
          const active = filter === pill.id;
          return (
            <button
              key={pill.id}
              type="button"
              onClick={() => setFilter(pill.id)}
              className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-[14px] font-medium transition-colors cursor-pointer ${
                active
                  ? 'bg-[#0B1A33] text-white'
                  : 'text-[#64748B] hover:text-[#0F172A] hover:bg-slate-50'
              }`}
            >
              <span>{pill.label}</span>
              <span
                className={`px-1.5 py-0.5 rounded text-[12px] leading-none font-semibold ${
                  active
                    ? 'bg-slate-700 text-slate-100'
                    : 'bg-slate-100 text-[#475569]'
                }`}
              >
                {pill.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Content */}
      {loading ? (
        <Skeleton className="h-[460px] w-full rounded-xl" />
      ) : view === 'list' ? (
        <TaskTable
          tasks={filteredTasks}
          team={team}
          onToggleComplete={handleToggleComplete}
          onStatusChange={handleStatusChange}
          onSyncCalendar={handleSyncCalendar}
          onDelete={handleDelete}
        />
      ) : (
        <PlannerView tasks={filteredTasks} onMoveTaskDay={handleMoveTaskDay} />
      )}

      <NewTaskModal open={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  );
}
