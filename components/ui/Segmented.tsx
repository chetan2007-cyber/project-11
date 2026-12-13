'use client';

import React from 'react';

export function Segmented<T extends string>({
  options,
  value,
  onChange,
}: {
  options: { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
}) {
  return (
    <div className="inline-flex items-center bg-white border border-[#E2E8F0] rounded-lg p-0.5">
      {options.map((opt) => {
        const active = opt.value === value;
        return (
          <button
            key={opt.value}
            type="button"
            onClick={() => onChange(opt.value)}
            className={`px-3.5 py-1.5 text-[13px] font-medium rounded-md transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0B65C2] ${
              active
                ? 'bg-[#0B1A33] text-white'
                : 'text-[#64748B] hover:text-[#0F172A]'
            }`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
