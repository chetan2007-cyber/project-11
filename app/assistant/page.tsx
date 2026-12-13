import React from 'react';
import { ChatCard } from '@/components/assistant/ChatCard';

export default function AssistantPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
          AI Assistant
        </h1>
        <p className="text-[15px] text-[#64748B] mt-0.5">
          Speak or type a command. HuddlePilot answers out loud and updates your tasks and calendar.
        </p>
      </div>

      <ChatCard />
    </div>
  );
}
