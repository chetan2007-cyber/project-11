'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutGrid,
  Mic,
  SquareCheck,
  CalendarDays,
  Sparkles,
  Settings,
  X,
} from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { ViewingAsSelect } from './ViewingAsSelect';

const NAV_ITEMS = [
  { href: '/', label: 'Dashboard', icon: LayoutGrid },
  { href: '/meetings', label: 'Meetings', icon: Mic },
  { href: '/tasks', label: 'My Tasks', icon: SquareCheck },
  { href: '/calendar', label: 'Calendar', icon: CalendarDays },
  { href: '/assistant', label: 'AI Assistant', icon: Sparkles },
  { href: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar({
  mobileOpen,
  onCloseMobile,
}: {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  const pathname = usePathname();
  const team = useHuddleStore((s) => s.team);
  const personaId = useHuddleStore((s) => s.personaId);
  const activePersona = team.find((m) => m.id === personaId) || team[0];

  const isActive = (href: string) => {
    if (href === '/') return pathname === '/';
    return pathname.startsWith(href);
  };

  const content = (isDrawer = false) => (
    <aside
      className={`flex flex-col h-full bg-[#0B1A33] text-white select-none ${
        isDrawer ? 'w-[248px]' : 'w-[72px] xl:w-[248px]'
      }`}
    >
      {/* Brand block */}
      <div className="px-5 py-4 border-b border-white/[0.08] flex items-center justify-between gap-3">
        <Link
          href="/"
          onClick={onCloseMobile}
          className="flex items-center gap-3 min-w-0"
        >
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[#1E88E5] to-[#0B65C2] flex items-center justify-center shrink-0 shadow-sm">
            <span className="text-white font-bold text-[16px] tracking-tight">HP</span>
          </div>
          <div className={`${isDrawer ? 'block' : 'hidden xl:block'} min-w-0`}>
            <div className="text-[17px] font-semibold text-white leading-tight truncate">
              HuddlePilot
            </div>
            <div className="text-[12px] text-slate-300 leading-tight mt-0.5 truncate">
              AI Workplace Assistant
            </div>
          </div>
        </Link>
        {isDrawer && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation"
            className="text-slate-300 hover:text-white p-1.5 rounded-lg hover:bg-white/10 cursor-pointer md:hidden"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onCloseMobile}
              title={item.label}
              className={`h-[44px] px-3 rounded-lg flex items-center gap-3 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#60A5FA] ${
                isDrawer ? 'justify-start' : 'justify-center xl:justify-start'
              } ${
                active
                  ? 'bg-[#16294A] text-white font-semibold'
                  : 'text-slate-300 hover:bg-white/5 hover:text-white font-normal'
              }`}
            >
              <Icon
                className={`w-[18px] h-[18px] shrink-0 ${
                  active ? 'text-[#60A5FA]' : 'text-slate-300'
                }`}
              />
              <span
                className={`${
                  isDrawer ? 'inline' : 'hidden xl:inline'
                } text-[14px] leading-none truncate`}
              >
                {item.label}
              </span>
            </Link>
          );
        })}
      </nav>

      {/* Bottom user block */}
      <div className="p-4 border-t border-white/[0.08] space-y-3">
        <div
          className={`flex items-center gap-2.5 ${
            isDrawer ? 'justify-start' : 'justify-center xl:justify-start'
          }`}
        >
          <div className="w-9 h-9 rounded-full bg-[#1E293B] flex items-center justify-center text-white font-semibold text-[13px] shrink-0">
            {activePersona.initials}
          </div>
          <div className={`${isDrawer ? 'block' : 'hidden xl:block'} min-w-0`}>
            <div className="text-[14px] font-semibold text-white truncate">
              {activePersona.name}
            </div>
            <div className="text-[12px] text-slate-400 truncate">
              {activePersona.title}
            </div>
          </div>
        </div>

        <div className={`${isDrawer ? 'block' : 'hidden xl:block'} space-y-1`}>
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            VIEWING AS
          </div>
          <ViewingAsSelect />
        </div>
      </div>
    </aside>
  );

  return (
    <>
      {/* Desktop / Tablet fixed sidebar */}
      <div className="hidden md:block fixed inset-y-0 left-0 z-30 w-[72px] xl:w-[248px]">
        {content(false)}
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/50"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 h-full">{content(true)}</div>
        </div>
      )}
    </>
  );
}
