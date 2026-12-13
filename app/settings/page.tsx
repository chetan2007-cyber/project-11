'use client';

import React, { Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Plug, SlidersHorizontal, Users } from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { UnderlineTabs } from '@/components/ui/Tabs';
import { PreferencesTab } from '@/components/settings/PreferencesTab';
import { TeamTab } from '@/components/settings/TeamTab';
import { IntegrationsTab } from '@/components/settings/IntegrationsTab';

function SettingsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const sectionParam = searchParams.get('section') || 'preferences';
  const activeTab = ['preferences', 'team', 'integrations'].includes(sectionParam)
    ? sectionParam
    : 'preferences';

  const personaId = useHuddleStore((s) => s.personaId);
  const team = useHuddleStore((s) => s.team);
  const activePersona = team.find((m) => m.id === personaId) || team[0];

  const handleTabChange = (next: string) => {
    router.replace(`/settings?section=${next}`);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[24px] font-semibold text-[#0F172A] tracking-tight">
          Settings
        </h1>
        <p className="text-[15px] text-[#64748B] mt-0.5">
          Preferences for {activePersona.name}, your team, and connected services.
        </p>
      </div>

      <UnderlineTabs
        tabs={[
          { id: 'preferences', label: 'Preferences', icon: SlidersHorizontal },
          { id: 'team', label: 'Team', icon: Users },
          { id: 'integrations', label: 'Integrations', icon: Plug },
        ]}
        activeTab={activeTab}
        onChange={handleTabChange}
      />

      {activeTab === 'preferences' && <PreferencesTab />}
      {activeTab === 'team' && <TeamTab />}
      {activeTab === 'integrations' && <IntegrationsTab />}
    </div>
  );
}

export default function SettingsPage() {
  return (
    <Suspense fallback={<div className="h-96 animate-pulse bg-slate-100 rounded-xl" />}>
      <SettingsContent />
    </Suspense>
  );
}
