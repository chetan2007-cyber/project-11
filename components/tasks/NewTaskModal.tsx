'use client';

import React, { useState } from 'react';
import { format } from 'date-fns';
import { useHuddleStore } from '@/lib/store';
import { TaskPriority } from '@/lib/mock-data';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';

export function NewTaskModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const personaId = useHuddleStore((s) => s.personaId);
  const team = useHuddleStore((s) => s.team);
  const tasks = useHuddleStore((s) => s.tasks);
  const addTask = useHuddleStore((s) => s.addTask);
  const addToast = useHuddleStore((s) => s.addToast);

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [assigneeId, setAssigneeId] = useState(personaId);
  const [date, setDate] = useState(format(new Date(), 'yyyy-MM-dd'));
  const [time, setTime] = useState('17:00');
  const [duration, setDuration] = useState('60');
  const [priority, setPriority] = useState<TaskPriority>('Medium');
  const [dependsOn, setDependsOn] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      addToast({ title: 'Task title is required', variant: 'warning' });
      return;
    }

    addTask({
      title: title.trim(),
      description: description.trim() || undefined,
      assigneeId,
      deadline: `${date}T${time}:00+05:30`,
      durationMinutes: parseInt(duration, 10) || 60,
      priority,
      status: 'pending',
      fromMeeting: 'Manual Entry',
      dependsOn: dependsOn || undefined,
    });

    addToast({
      title: 'Task created',
      description: title.trim(),
      variant: 'success',
    });
    setTitle('');
    setDescription('');
    setDependsOn('');
    onClose();
  };

  return (
    <Modal open={open} onClose={onClose} title="New Task">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor="nt-title" className="block text-[14px] font-medium text-[#0F172A]">
            Task Title
          </label>
          <input
            id="nt-title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Review API documentation"
            className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="nt-desc" className="block text-[14px] font-medium text-[#0F172A]">
            Description
          </label>
          <textarea
            id="nt-desc"
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional context or acceptance notes"
            className="w-full p-3 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label htmlFor="nt-assignee" className="block text-[14px] font-medium text-[#0F172A]">
              Assignee
            </label>
            <select
              id="nt-assignee"
              value={assigneeId}
              onChange={(e) => setAssigneeId(e.target.value)}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              {team.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="nt-priority" className="block text-[14px] font-medium text-[#0F172A]">
              Priority
            </label>
            <select
              id="nt-priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value as TaskPriority)}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div className="space-y-1.5">
            <label htmlFor="nt-date" className="block text-[13px] font-medium text-[#0F172A]">
              Deadline Date
            </label>
            <input
              id="nt-date"
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="nt-time" className="block text-[13px] font-medium text-[#0F172A]">
              Time
            </label>
            <input
              id="nt-time"
              type="time"
              value={time}
              onChange={(e) => setTime(e.target.value)}
              className="w-full h-10 px-2.5 rounded-lg border border-[#E2E8F0] text-[13px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="nt-dur" className="block text-[13px] font-medium text-[#0F172A]">
              Duration (min)
            </label>
            <input
              id="nt-dur"
              type="number"
              min={5}
              step={5}
              value={duration}
              onChange={(e) => setDuration(e.target.value)}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <label htmlFor="nt-dep" className="block text-[14px] font-medium text-[#0F172A]">
            Depends On
          </label>
          <select
            id="nt-dep"
            value={dependsOn}
            onChange={(e) => setDependsOn(e.target.value)}
            className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          >
            <option value="">None</option>
            {tasks.slice(0, 10).map((t) => (
              <option key={t.id} value={t.title}>
                {t.title.slice(0, 60)}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary">
            Save Task
          </Button>
        </div>
      </form>
    </Modal>
  );
}
