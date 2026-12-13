'use client';

import React from 'react';
import { CalendarCheck, CheckSquare, Volume2 } from 'lucide-react';
import { ChatMessage } from '@/lib/mock-data';
import { useHuddleStore } from '@/lib/store';
import { speakText } from '@/hooks/useSpeech';

export function MessageBubble({ message }: { message: ChatMessage }) {
  const settings = useHuddleStore((s) => s.settings);
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="bg-[#0B1A33] text-white rounded-xl px-4 py-3 max-w-[640px] text-[15px] leading-relaxed whitespace-pre-wrap">
          {message.content}
        </div>
      </div>
    );
  }

  const langCode = message.language || settings.preferredLanguage || 'en-IN';

  return (
    <div className="flex flex-col items-start gap-2">
      <div className="bg-[#F8FAFC] border border-[#E2E8F0] text-[#0F172A] rounded-xl px-5 py-3.5 max-w-[760px] text-[15px] leading-relaxed whitespace-pre-wrap">
        <p>{message.content}</p>

        {message.actionCard && (
          <div className="mt-3 bg-white border border-[#E2E8F0] rounded-lg px-3.5 py-2.5 flex items-center gap-3">
            {message.actionCard.type === 'event_created' ? (
              <CalendarCheck className="w-4 h-4 text-[#047857] shrink-0" />
            ) : (
              <CheckSquare className="w-4 h-4 text-[#0B65C2] shrink-0" />
            )}
            <div className="min-w-0">
              <div className="text-[13px] font-semibold text-[#0F172A] truncate">
                {message.actionCard.title}
              </div>
              <div className="text-[12px] text-[#64748B]">
                {message.actionCard.meta}
              </div>
            </div>
          </div>
        )}
      </div>

      <button
        type="button"
        onClick={() => speakText(message.content, langCode, settings.voiceVolume)}
        className="inline-flex items-center gap-1.5 text-[13px] font-medium text-[#0B65C2] hover:underline cursor-pointer pl-1"
      >
        <Volume2 className="w-3.5 h-3.5" />
        <span>Speak again ({langCode})</span>
      </button>
    </div>
  );
}
