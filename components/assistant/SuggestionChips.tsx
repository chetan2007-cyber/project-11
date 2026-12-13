'use client';

import React from 'react';
import { TRY_SAYING_CHIPS } from '@/lib/mock-data';

export function SuggestionChips({
  onSelect,
}: {
  onSelect: (chip: string) => void;
}) {
  return (
    <div className="space-y-2">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
        TRY SAYING
      </div>
      <div className="flex flex-wrap gap-2 max-h-24 overflow-y-auto pr-1">
        {TRY_SAYING_CHIPS.map((chip) => (
          <button
            key={chip}
            type="button"
            onClick={() => onSelect(chip)}
            className="px-3.5 py-1.5 rounded-full bg-white border border-[#E2E8F0] hover:border-[#0B65C2] hover:bg-[#EFF6FF]/60 text-[13px] text-[#0F172A] transition-colors cursor-pointer text-left"
          >
            {chip}
          </button>
        ))}
      </div>
    </div>
  );
}
