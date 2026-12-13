'use client';

import React, { useState } from 'react';
import { Pencil, Plus, Users } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { Role, TeamMember } from '@/lib/mock-data';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';

export function TeamTab() {
  const team = useHuddleStore((s) => s.team);
  const tasks = useHuddleStore((s) => s.tasks);
  const personaId = useHuddleStore((s) => s.personaId);
  const setPersona = useHuddleStore((s) => s.setPersona);
  const addTeamMember = useHuddleStore((s) => s.addTeamMember);
  const updateTeamMember = useHuddleStore((s) => s.updateTeamMember);
  const addToast = useHuddleStore((s) => s.addToast);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [title, setTitle] = useState('');
  const [role, setRole] = useState<Role>('employee');
  const [aliases, setAliases] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const [editingMember, setEditingMember] = useState<TeamMember | null>(null);
  const [editName, setEditName] = useState('');
  const [editTitle, setEditTitle] = useState('');
  const [editRole, setEditRole] = useState<Role>('employee');
  const [editAliases, setEditAliases] = useState('');

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !title.trim()) {
      setFormError('Please enter Full Name, Work Email, and Job Title.');
      return;
    }
    setFormError(null);
    addTeamMember({
      name: name.trim(),
      email: email.trim(),
      title: title.trim(),
      role,
      aliases: aliases
        .split(',')
        .map((a) => a.trim())
        .filter(Boolean),
    });
    addToast({
      title: 'Team member added',
      description: name.trim(),
      variant: 'success',
    });
    setName('');
    setEmail('');
    setTitle('');
    setAliases('');
  };

  const openEdit = (m: TeamMember) => {
    setEditingMember(m);
    setEditName(m.name);
    setEditTitle(m.title);
    setEditRole(m.role);
    setEditAliases(m.aliases.join(', '));
  };

  const saveEdit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingMember) return;
    updateTeamMember(editingMember.id, {
      name: editName.trim() || editingMember.name,
      title: editTitle.trim() || editingMember.title,
      role: editRole,
      aliases: editAliases
        .split(',')
        .map((a) => a.trim())
        .filter(Boolean),
    });
    addToast({ title: 'Member updated', variant: 'success' });
    setEditingMember(null);
  };

  return (
    <div className="space-y-5">
      <p className="text-[15px] text-[#64748B]">
        Team members, roles and speaker aliases. Aliases help HuddlePilot match transcript speakers to people.
      </p>

      <div className="grid grid-cols-1 lg:grid-cols-[35%_1fr] gap-6 items-start">
        {/* Add Team Member */}
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-5">
            <Plus className="w-5 h-5 text-[#0F172A]" />
            <h3 className="text-[17px] font-semibold text-[#0F172A]">
              Add Team Member
            </h3>
          </div>

          <form onSubmit={handleAdd} className="space-y-4">
            <input
              type="text"
              placeholder="Full Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
            <input
              type="email"
              placeholder="Work Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
            <input
              type="text"
              placeholder="Job Title (e.g. QA Engineer)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />
            <select
              aria-label="Role"
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            >
              <option value="employee">Employee (Own Tasks)</option>
              <option value="team lead">Team Lead (Team Tasks)</option>
              <option value="manager">Manager (All Tasks)</option>
            </select>
            <input
              type="text"
              placeholder="Speaker aliases (comma separated)"
              value={aliases}
              onChange={(e) => setAliases(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
            />

            {formError && (
              <p className="text-[13px] text-[#C81E1E] font-medium">{formError}</p>
            )}

            <Button type="submit" variant="primary" className="w-full">
              Add Employee
            </Button>
          </form>
        </Card>

        {/* Team Directory */}
        <Card className="overflow-hidden">
          <div className="px-6 py-4 border-b border-[#E2E8F0] flex items-center gap-2">
            <Users className="w-5 h-5 text-[#0F172A]" />
            <h3 className="text-[17px] font-semibold text-[#0F172A]">
              Team Directory
            </h3>
          </div>

          <div className="divide-y divide-[#E2E8F0]">
            {team.map((m) => {
              const memberTasks = tasks.filter((t) => t.assigneeId === m.id);
              const openCount = memberTasks.filter(
                (t) => t.status !== 'completed'
              ).length;
              const isCurrent = m.id === personaId;

              return (
                <div
                  key={m.id}
                  className="px-6 py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                >
                  <div className="flex items-start gap-4 min-w-0">
                    <div className="w-[52px] h-[52px] rounded-full bg-[#1E293B] text-white font-semibold text-[16px] flex items-center justify-center shrink-0">
                      {m.initials}
                    </div>
                    <div className="min-w-0">
                      <div className="text-[18px] font-medium text-[#0F172A]">
                        {m.name}
                      </div>
                      <div className="text-[14px] text-[#64748B] truncate">
                        {m.title} · {m.email}
                      </div>
                      <div className="text-[12px] text-[#94A3B8] mt-1">
                        Role: {m.role} · Speaker Aliases: {m.aliases.join(', ') || 'None'}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2.5 shrink-0">
                    <span className="px-3 py-1 rounded-full bg-slate-100 text-[13px] font-medium text-[#475569]">
                      {openCount} open / {memberTasks.length} total tasks
                    </span>

                    <Button
                      variant="outline"
                      size="sm"
                      className="w-9 h-9 p-0"
                      aria-label={`Edit ${m.name}`}
                      onClick={() => openEdit(m)}
                    >
                      <Pencil className="w-4 h-4" />
                    </Button>

                    {!isCurrent && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setPersona(m.id);
                          addToast({
                            title: `Switched view to ${m.name}`,
                            variant: 'info',
                          });
                        }}
                      >
                        Switch View
                      </Button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      {/* Edit Modal */}
      <Modal
        open={!!editingMember}
        onClose={() => setEditingMember(null)}
        title="Edit Team Member"
      >
        <form onSubmit={saveEdit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="block text-[14px] font-medium text-[#0F172A]">
              Full Name
            </label>
            <input
              type="text"
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px]"
            />
          </div>
          <div className="space-y-1.5">
            <label className="block text-[14px] font-medium text-[#0F172A]">
              Job Title
            </label>
            <input
              type="text"
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px]"
            />
          </div>
          <div className="space-y-1.5">
            <label className="block text-[14px] font-medium text-[#0F172A]">
              Role
            </label>
            <select
              value={editRole}
              onChange={(e) => setEditRole(e.target.value as Role)}
              className="w-full h-10 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px]"
            >
              <option value="employee">Employee (Own Tasks)</option>
              <option value="team lead">Team Lead (Team Tasks)</option>
              <option value="manager">Manager (All Tasks)</option>
            </select>
          </div>
          <div className="space-y-1.5">
            <label className="block text-[14px] font-medium text-[#0F172A]">
              Speaker Aliases (comma separated)
            </label>
            <input
              type="text"
              value={editAliases}
              onChange={(e) => setEditAliases(e.target.value)}
              className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[14px]"
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setEditingMember(null)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
