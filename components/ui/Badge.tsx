import React from 'react';

export function PriorityBadge({ priority }: { priority: 'High' | 'Medium' | 'Low' }) {
  if (priority === 'High') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[12px] font-medium bg-[#FEF9E7] text-[#B45309] border border-[#FDE68A]/60 shrink-0">
        High
      </span>
    );
  }
  if (priority === 'Medium') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[12px] font-medium bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]/60 shrink-0">
        Medium
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[12px] font-medium bg-slate-100 text-slate-600 shrink-0">
      Low
    </span>
  );
}

export function MeetingStatusBadge({ status }: { status: 'Confirmed' | 'Needs review' }) {
  if (status === 'Confirmed') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[12px] font-medium bg-[#ECFDF5] text-[#047857] shrink-0">
        Confirmed
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[12px] font-medium bg-[#FFFBEB] text-[#B45309] shrink-0">
      Needs review
    </span>
  );
}
