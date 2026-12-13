import React from 'react';

export function Keycap({
  label,
  dark = false,
}: {
  label: string;
  dark?: boolean;
}) {
  if (dark) {
    return (
      <kbd className="inline-flex items-center justify-center px-1.5 py-0.5 text-[11px] font-mono font-medium bg-white/15 text-white border border-white/25 border-b-2 rounded-md leading-none">
        {label}
      </kbd>
    );
  }
  return (
    <kbd className="inline-flex items-center justify-center px-2 py-1 text-[12px] font-mono font-medium bg-white text-[#0F172A] border border-[#CBD5E1] border-b-2 rounded-md leading-none shadow-2xs">
      {label}
    </kbd>
  );
}

export function KeycapGroup({
  keys,
  dark = false,
}: {
  keys: string[];
  dark?: boolean;
}) {
  return (
    <span className="inline-flex items-center gap-1">
      {keys.map((k, idx) => (
        <React.Fragment key={`${k}-${idx}`}>
          {idx > 0 && (
            <span className={`text-[11px] ${dark ? 'text-slate-300' : 'text-[#64748B]'}`}>+</span>
          )}
          <Keycap label={k} dark={dark} />
        </React.Fragment>
      ))}
    </span>
  );
}
