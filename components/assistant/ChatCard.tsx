'use client';

import React, { useEffect, useRef, useState } from 'react';
import { useHuddleStore } from '@/lib/store';
import { evaluateAssistantCommand } from '@/lib/assistant-rules';
import { sendVoiceCommand } from '@/lib/api/voice';
import { speakText } from '@/hooks/useSpeech';
import { Card } from '@/components/ui/Card';
import { MessageBubble } from './MessageBubble';
import { SuggestionChips } from './SuggestionChips';
import { Composer } from './Composer';

export function ChatCard() {
  const personaId = useHuddleStore((s) => s.personaId);
  const team = useHuddleStore((s) => s.team);
  const tasks = useHuddleStore((s) => s.tasks);
  const events = useHuddleStore((s) => s.events);
  const settings = useHuddleStore((s) => s.settings);
  const messages = useHuddleStore((s) => s.messages);
  const composerDraft = useHuddleStore((s) => s.composerDraft);
  const setComposerDraft = useHuddleStore((s) => s.setComposerDraft);
  const addMessage = useHuddleStore((s) => s.addMessage);
  const addEvent = useHuddleStore((s) => s.addEvent);
  const addTask = useHuddleStore((s) => s.addTask);
  const isAuthenticated = useHuddleStore((s) => s.isAuthenticated);
  const hydrateFromBackend = useHuddleStore((s) => s.hydrateFromBackend);

  const [language, setLanguage] = useState('Auto Detect (EN / KN / HI / TA / TE)');
  const [typing, setTyping] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const activePersona = team.find((m) => m.id === personaId) || team[0];

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, typing]);

  const sendCommand = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    addMessage({ role: 'user', content: trimmed });
    setComposerDraft('');
    setTyping(true);

    if (isAuthenticated) {
      try {
        const langHint = language === 'Kannada' ? 'kn' : language === 'English' ? 'en' : undefined;
        const res = await sendVoiceCommand({ text: trimmed, language: langHint });
        addMessage({
          role: 'assistant',
          content: res.response_text,
          language: res.language === 'kn' ? 'kn-IN' : 'en-IN',
        });
        if (['COMPLETE_TASK', 'SCHEDULE_MEETING', 'ADD_REMINDER'].includes(res.intent)) {
          await hydrateFromBackend();
        }
        if (settings.enableSpokenReminders) {
          speakText(res.response_text, res.language === 'kn' ? 'kn-IN' : 'en-IN', settings.voiceVolume);
        }
      } catch (err) {
        addMessage({
          role: 'assistant',
          content: err instanceof Error ? err.message : 'Unable to process command on backend.',
        });
      } finally {
        setTyping(false);
      }
      return;
    }

    setTimeout(() => {
      const result = evaluateAssistantCommand(trimmed, {
        personaId,
        personaName: activePersona.name,
        tasks,
        events,
      });

      if (result.createdEvent) {
        addEvent(result.createdEvent);
      }
      if (result.createdTask) {
        addTask(result.createdTask);
      }

      addMessage({
        role: 'assistant',
        content: result.reply,
        language: result.language,
        actionCard: result.actionCard,
      });
      setTyping(false);

      if (settings.enableSpokenReminders) {
        speakText(result.reply, result.language, settings.voiceVolume);
      }
    }, 450);
  };

  return (
    <Card className="w-full overflow-hidden flex flex-col">
      {/* Header */}
      <div className="px-6 py-5">
        <h2 className="text-[18px] font-semibold text-[#0F172A]">
          HuddlePilot Assistant
        </h2>
        <p className="text-[14px] text-[#64748B] mt-0.5">
          {activePersona.name} · Google Calendar Service Account
        </p>
      </div>

      {/* Language Row */}
      <div className="px-6 py-3 border-y border-[#E2E8F0] bg-[#F8FAFC]/50 flex items-center justify-between gap-4">
        <label
          htmlFor="assistant-language"
          className="text-[14px] font-medium text-[#0F172A]"
        >
          Language
        </label>
        <select
          id="assistant-language"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className="h-9 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
        >
          <option>Auto Detect (EN / KN / HI / TA / TE)</option>
          <option>English</option>
          <option>Kannada</option>
          <option>Hindi</option>
          <option>Tamil</option>
          <option>Telugu</option>
        </select>
      </div>

      {/* Chat Area */}
      <div
        ref={scrollRef}
        className="px-6 py-6 min-h-[360px] max-h-[500px] overflow-y-auto space-y-5 flex-1"
      >
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {typing && (
          <div className="flex items-center gap-1.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-4 py-3 w-fit">
            <span className="w-2 h-2 rounded-full bg-[#94A3B8] animate-bounce" />
            <span
              className="w-2 h-2 rounded-full bg-[#94A3B8] animate-bounce"
              style={{ animationDelay: '120ms' }}
            />
            <span
              className="w-2 h-2 rounded-full bg-[#94A3B8] animate-bounce"
              style={{ animationDelay: '240ms' }}
            />
          </div>
        )}
      </div>

      {/* Suggestions & Composer */}
      <div className="px-6 py-4 border-t border-[#E2E8F0] bg-white space-y-4">
        <SuggestionChips onSelect={(chip) => sendCommand(chip)} />
        <Composer
          value={composerDraft}
          onChange={setComposerDraft}
          onSend={() => sendCommand(composerDraft)}
          disabled={typing}
        />
      </div>
    </Card>
  );
}
