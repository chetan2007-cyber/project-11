'use client';

import React from 'react';
import { ChevronDown } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';

function roleLabel(role: string) {
  if (role === 'team lead') return 'Team Lead';
  if (role === 'manager') return 'Manager';
  return 'Employee';
}

export function ViewingAsSelect() {
  const team = useHuddleStore((s) => s.team);
  const personaId = useHuddleStore((s) => s.personaId);
  const setPersona = useHuddleStore((s) => s.setPersona);
  const addToast = useHuddleStore((s) => s.addToast);

  return (
    <div className="relative">
      <select
        aria-label="Viewing As"
        value={personaId}
        onChange={(e) => {
          const next = team.find((m) => m.id === e.target.value);
          setPersona(e.target.value);
          if (next) {
            addToast({
              title: `Viewing as ${next.name}`,
              description: `${next.title} (${roleLabel(next.role)})`,
              variant: 'info',
            });
          }
        }}
        className="w-full appearance-none bg-[#0F2242] border border-white/15 text-white text-[13px] font-medium rounded-lg px-3 py-2.5 pr-8 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#60A5FA]"
      >
        {team.map((member) => (
          <option key={member.id} value={member.id} className="bg-[#0B1A33] text-white">
            {member.name} ({roleLabel(member.role)})
          </option>
        ))}
      </select>
      <ChevronDown className="w-4 h-4 text-slate-300 pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
    </div>
  );
}
