import React from 'react';
import { LucideIcon } from 'lucide-react';
import { Card } from '@/components/ui/Card';

export function StatCard({
  label,
  value,
  subtext,
  icon: Icon,
  danger = false,
}: {
  label: string;
  value: string | number;
  subtext: string;
  icon: LucideIcon;
  danger?: boolean;
}) {
  return (
    <Card className="p-4 flex flex-col justify-between">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-[#64748B]">{label}</span>
        <Icon className="w-4 h-4 text-[#94A3B8] shrink-0" />
      </div>
      <div className="mt-2.5">
        <div
          className={`text-[26px] font-semibold leading-none tabular-nums ${
            danger ? 'text-[#C81E1E]' : 'text-[#0F172A]'
          }`}
        >
          {value}
        </div>
        <div className="text-[12px] text-[#64748B] mt-1.5">{subtext}</div>
      </div>
    </Card>
  );
}
