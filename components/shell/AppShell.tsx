'use client';

import React, { useState } from 'react';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { VoiceOverlay } from '@/components/voice/VoiceOverlay';
import { Toaster } from '@/components/ui/Toast';

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <Sidebar
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="md:pl-[72px] xl:pl-[248px] flex flex-col min-h-screen">
        <Header onOpenMobileMenu={() => setMobileOpen(true)} />
        <main className="flex-1 px-6 md:px-10 pt-7 pb-10 max-w-[1600px] w-full">
          <div className="animate-page-enter">{children}</div>
        </main>
      </div>

      <VoiceOverlay />
      <Toaster />
    </div>
  );
}
