'use client';

import React from 'react';
import Link from 'next/link';
import { X } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';

export function Toaster() {
  const toasts = useHuddleStore((s) => s.toasts);
  const dismissToast = useHuddleStore((s) => s.dismissToast);

  if (toasts.length === 0) return null;

  return (
    <div
      className="fixed bottom-6 right-6 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none"
      aria-live="polite"
    >
      {toasts.map((toast) => {
        const borderColors: Record<string, string> = {
          success: 'border-l-[#047857]',
          info: 'border-l-[#0B65C2]',
          warning: 'border-l-[#B45309]',
          error: 'border-l-[#C81E1E]',
        };
        const leftBorder = borderColors[toast.variant || 'info'];

        return (
          <div
            key={toast.id}
            className={`pointer-events-auto bg-white rounded-lg border border-[#E2E8F0] border-l-4 ${leftBorder} shadow-lg p-3.5 flex items-start justify-between gap-3 animate-page-enter`}
          >
            <div className="min-w-0 flex-1">
              <p className="text-[14px] font-medium text-[#0F172A] leading-snug">
                {toast.title}
              </p>
              {toast.description && (
                <p className="text-[13px] text-[#64748B] mt-0.5 leading-snug">
                  {toast.description}
                </p>
              )}
              {toast.actionLabel && toast.onAction && (
                <button
                  type="button"
                  onClick={() => {
                    toast.onAction?.();
                    dismissToast(toast.id);
                  }}
                  className="mt-1.5 text-[13px] font-medium text-[#0B65C2] hover:underline cursor-pointer"
                >
                  {toast.actionLabel}
                </button>
              )}
              {toast.actionLabel && toast.href && (
                <Link
                  href={toast.href}
                  onClick={() => dismissToast(toast.id)}
                  className="inline-block mt-1.5 text-[13px] font-medium text-[#0B65C2] hover:underline"
                >
                  {toast.actionLabel}
                </Link>
              )}
            </div>
            <button
              type="button"
              onClick={() => dismissToast(toast.id)}
              aria-label="Dismiss notification"
              className="text-[#64748B] hover:text-[#0F172A] p-0.5 rounded cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
