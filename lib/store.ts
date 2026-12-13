'use client';

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import {
  CalendarEvent,
  ChatMessage,
  FollowUpSuggestion,
  INITIAL_EVENTS,
  INITIAL_FOLLOW_UPS,
  INITIAL_MEETINGS,
  INITIAL_MESSAGES,
  INITIAL_SETTINGS,
  INITIAL_TASKS,
  INITIAL_TEAM,
  Meeting,
  ExtractedTask,
  Task,
  TeamMember,
  UserSettings,
} from './mock-data';
import { getInitials } from './format';

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant?: 'success' | 'info' | 'warning' | 'error';
  actionLabel?: string;
  onAction?: () => void;
  href?: string;
}

export interface VoiceOverlayState {
  isOpen: boolean;
  status: 'idle' | 'listening' | 'processing' | 'error';
  errorMessage?: string;
  interimText: string;
  triggeredBy: 'hotkey' | 'button';
}

interface HuddlePilotState {
  personaId: string;
  team: TeamMember[];
  tasks: Task[];
  meetings: Meeting[];
  events: CalendarEvent[];
  followUps: FollowUpSuggestion[];
  settings: UserSettings;
  messages: ChatMessage[];
  composerDraft: string;
  toasts: ToastItem[];
  voiceOverlay: VoiceOverlayState;
  hasHydrated: boolean;

  setHasHydrated: (v: boolean) => void;
  setPersona: (id: string) => void;

  // Tasks
  addTask: (task: Omit<Task, 'id'>) => Task;
  updateTask: (id: string, patch: Partial<Task>) => void;
  deleteTask: (id: string) => Task | undefined;
  restoreTask: (task: Task) => void;

  // Meetings
  addMeeting: (meeting: Omit<Meeting, 'id'>) => Meeting;
  updateExtractedTask: (meetingId: string, taskId: string, patch: Partial<ExtractedTask>) => void;
  confirmExtractedTask: (meetingId: string, taskId: string) => void;
  discardExtractedTask: (meetingId: string, taskId: string) => void;
  confirmAllMeetingTasks: (meetingId: string) => void;

  // Calendar
  addEvent: (event: Omit<CalendarEvent, 'id'>) => CalendarEvent;
  updateEvent: (id: string, patch: Partial<CalendarEvent>) => void;
  deleteEvent: (id: string) => void;
  markFollowUpAdded: (id: string) => void;

  // Team
  addTeamMember: (member: Omit<TeamMember, 'id' | 'initials'>) => TeamMember;
  updateTeamMember: (id: string, patch: Partial<TeamMember>) => void;

  // Settings
  updateSettings: (patch: Partial<UserSettings>) => void;

  // Assistant
  addMessage: (msg: Omit<ChatMessage, 'id' | 'timestamp'>) => ChatMessage;
  setComposerDraft: (text: string) => void;

  // Toasts
  addToast: (toast: Omit<ToastItem, 'id'>) => string;
  dismissToast: (id: string) => void;

  // Voice overlay
  setVoiceOverlay: (patch: Partial<VoiceOverlayState>) => void;
}

export const useHuddleStore = create<HuddlePilotState>()(
  persist(
    (set, get) => ({
      personaId: 'rahul',
      team: INITIAL_TEAM,
      tasks: INITIAL_TASKS,
      meetings: INITIAL_MEETINGS,
      events: INITIAL_EVENTS,
      followUps: INITIAL_FOLLOW_UPS,
      settings: INITIAL_SETTINGS,
      messages: INITIAL_MESSAGES,
      composerDraft: '',
      toasts: [],
      voiceOverlay: {
        isOpen: false,
        status: 'idle',
        interimText: '',
        triggeredBy: 'button',
      },
      hasHydrated: false,

      setHasHydrated: (v) => set({ hasHydrated: v }),
      setPersona: (id) => set({ personaId: id }),

      addTask: (taskData) => {
        const newTask: Task = {
          ...taskData,
          id: `t-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        };
        set((s) => ({ tasks: [newTask, ...s.tasks] }));
        return newTask;
      },

      updateTask: (id, patch) =>
        set((s) => ({
          tasks: s.tasks.map((t) => (t.id === id ? { ...t, ...patch } : t)),
        })),

      deleteTask: (id) => {
        const existing = get().tasks.find((t) => t.id === id);
        if (!existing) return undefined;
        set((s) => ({ tasks: s.tasks.filter((t) => t.id !== id) }));
        return existing;
      },

      restoreTask: (task) =>
        set((s) => ({
          tasks: [task, ...s.tasks],
        })),

      addMeeting: (meetingData) => {
        const newMeeting: Meeting = {
          ...meetingData,
          id: `m-${Date.now()}`,
        };
        set((s) => ({ meetings: [newMeeting, ...s.meetings] }));
        return newMeeting;
      },

      updateExtractedTask: (meetingId, taskId, patch) =>
        set((s) => ({
          meetings: s.meetings.map((m) =>
            m.id === meetingId
              ? {
                  ...m,
                  extractedTasks: m.extractedTasks.map((et) =>
                    et.id === taskId ? { ...et, ...patch } : et
                  ),
                }
              : m
          ),
        })),

      confirmExtractedTask: (meetingId, taskId) => {
        const meeting = get().meetings.find((m) => m.id === meetingId);
        const et = meeting?.extractedTasks.find((t) => t.id === taskId);
        if (!meeting || !et || et.status === 'confirmed') return;

        get().addTask({
          title: et.title,
          assigneeId: et.assigneeId,
          deadline: et.deadline,
          durationMinutes: et.durationMinutes,
          priority: et.priority,
          status: 'pending',
          fromMeeting: meeting.title,
        });

        set((s) => ({
          meetings: s.meetings.map((m) =>
            m.id === meetingId
              ? {
                  ...m,
                  extractedTasks: m.extractedTasks.map((item) =>
                    item.id === taskId ? { ...item, status: 'confirmed' } : item
                  ),
                }
              : m
          ),
        }));
      },

      discardExtractedTask: (meetingId, taskId) =>
        set((s) => ({
          meetings: s.meetings.map((m) =>
            m.id === meetingId
              ? {
                  ...m,
                  extractedTasks: m.extractedTasks.map((item) =>
                    item.id === taskId ? { ...item, status: 'discarded' } : item
                  ),
                }
              : m
          ),
        })),

      confirmAllMeetingTasks: (meetingId) => {
        const meeting = get().meetings.find((m) => m.id === meetingId);
        if (!meeting) return;
        for (const et of meeting.extractedTasks) {
          if (et.status === 'pending') {
            get().addTask({
              title: et.title,
              assigneeId: et.assigneeId,
              deadline: et.deadline,
              durationMinutes: et.durationMinutes,
              priority: et.priority,
              status: 'pending',
              fromMeeting: meeting.title,
            });
          }
        }
        set((s) => ({
          meetings: s.meetings.map((m) =>
            m.id === meetingId
              ? {
                  ...m,
                  status: 'Confirmed',
                  extractedTasks: m.extractedTasks.map((et) =>
                    et.status === 'pending' ? { ...et, status: 'confirmed' } : et
                  ),
                }
              : m
          ),
        }));
      },

      addEvent: (eventData) => {
        const newEvent: CalendarEvent = {
          ...eventData,
          id: `ev-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        };
        set((s) => ({ events: [...s.events, newEvent] }));
        return newEvent;
      },

      updateEvent: (id, patch) =>
        set((s) => ({
          events: s.events.map((e) => (e.id === id ? { ...e, ...patch } : e)),
        })),

      deleteEvent: (id) =>
        set((s) => ({
          events: s.events.filter((e) => e.id !== id),
        })),

      markFollowUpAdded: (id) =>
        set((s) => ({
          followUps: s.followUps.map((f) =>
            f.id === id ? { ...f, addedToCalendar: true } : f
          ),
        })),

      addTeamMember: (memberData) => {
        const newMember: TeamMember = {
          ...memberData,
          id: memberData.name.toLowerCase().replace(/[^a-z0-9]/g, '') + '-' + Date.now().toString().slice(-3),
          initials: getInitials(memberData.name),
        };
        set((s) => ({ team: [...s.team, newMember] }));
        return newMember;
      },

      updateTeamMember: (id, patch) =>
        set((s) => ({
          team: s.team.map((m) =>
            m.id === id
              ? {
                  ...m,
                  ...patch,
                  initials: patch.name ? getInitials(patch.name) : m.initials,
                }
              : m
          ),
        })),

      updateSettings: (patch) =>
        set((s) => ({
          settings: { ...s.settings, ...patch },
        })),

      addMessage: (msg) => {
        const newMsg: ChatMessage = {
          ...msg,
          id: `msg-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          timestamp: new Date().toISOString(),
        };
        set((s) => ({ messages: [...s.messages, newMsg] }));
        return newMsg;
      },

      setComposerDraft: (text) => set({ composerDraft: text }),

      addToast: (toast) => {
        const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
        set((s) => ({ toasts: [...s.toasts, { ...toast, id }] }));
        setTimeout(() => {
          get().dismissToast(id);
        }, 4500);
        return id;
      },

      dismissToast: (id) =>
        set((s) => ({
          toasts: s.toasts.filter((t) => t.id !== id),
        })),

      setVoiceOverlay: (patch) =>
        set((s) => ({
          voiceOverlay: { ...s.voiceOverlay, ...patch },
        })),
    }),
    {
      name: 'huddlepilot-store-v1',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        personaId: state.personaId,
        team: state.team,
        tasks: state.tasks,
        meetings: state.meetings,
        events: state.events,
        followUps: state.followUps,
        settings: state.settings,
        messages: state.messages,
      }),
      onRehydrateStorage: () => (state) => {
        state?.setHasHydrated(true);
      },
    }
  )
);
