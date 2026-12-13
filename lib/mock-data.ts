export type Role = 'employee' | 'team lead' | 'manager';

export interface TeamMember {
  id: string;
  name: string;
  initials: string;
  title: string;
  email: string;
  role: Role;
  aliases: string[];
}

export type TaskPriority = 'High' | 'Medium' | 'Low';
export type TaskStatus = 'pending' | 'in_progress' | 'completed';

export interface Task {
  id: string;
  title: string;
  description?: string;
  assigneeId: string;
  deadline: string; // ISO string
  durationMinutes: number;
  priority: TaskPriority;
  status: TaskStatus;
  fromMeeting: string;
  dependsOn?: string;
  calendarSynced?: boolean;
}

export interface TranscriptLine {
  id: string;
  speaker: string; // e.g., "Speaker 0" or "Ananya Rao"
  timestamp: string;
  text: string;
}

export interface ExtractedTask {
  id: string;
  title: string;
  assigneeId: string;
  deadline: string;
  durationMinutes: number;
  priority: TaskPriority;
  status: 'pending' | 'confirmed' | 'discarded';
}

export interface Meeting {
  id: string;
  title: string;
  date: string; // ISO string
  language: string;
  status: 'Confirmed' | 'Needs review';
  tasksExtractedCount: number;
  summary: string;
  transcript: TranscriptLine[];
  extractedTasks: ExtractedTask[];
}

export interface CalendarEvent {
  id: string;
  title: string;
  date: string; // YYYY-MM-DD
  startTime: string; // HH:mm
  endTime: string; // HH:mm
  source: 'google' | 'huddlepilot';
  status: 'Confirmed' | 'Completed' | 'Tentative';
  attendees: string[];
  location: string;
  description?: string;
}

export interface FollowUpSuggestion {
  id: string;
  title: string;
  fromMeeting: string;
  suggestedDate: string; // YYYY-MM-DD
  startTime: string;
  endTime: string;
  attendees: string[];
  addedToCalendar: boolean;
}

export interface ShortcutConfig {
  code: string; // e.g., 'Space'
  ctrl: boolean;
  alt: boolean;
  shift: boolean;
  meta: boolean;
  label: string; // e.g., 'Ctrl + Space'
  keys: string[]; // e.g., ['Ctrl', 'Space']
  mode: 'hold' | 'toggle';
  soundCue: boolean;
  showFloatingRecorder: boolean;
  autoSend: boolean;
}

export interface UserSettings {
  workdayStart: string;
  workdayEnd: string;
  timezone: string;
  workingDays: string[]; // ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
  shortcut: ShortcutConfig;
  preferredLanguage: string; // 'en-IN' | 'kn-IN' | 'hi-IN' | 'ta-IN' | 'te-IN'
  advanceReminderMinutes: number;
  voiceVolume: number; // 0-100
  enableSpokenReminders: boolean;
  enableMotivationalMessages: boolean;
  enableDesktopNotifications: boolean;
  googleAccountConnected: boolean;
  googleAccountEmail: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  language?: string;
  timestamp: string;
  actionCard?: {
    type: 'event_created' | 'task_created';
    title: string;
    meta: string;
  };
}

export interface ReminderItem {
  id: string;
  title: string;
  timeLabel: string;
  type: 'overdue' | 'daily' | 'meeting';
}

export const INITIAL_TEAM: TeamMember[] = [
  {
    id: 'rahul',
    name: 'Rahul Sharma',
    initials: 'RS',
    title: 'Backend Engineer',
    email: 'rahul@huddlepilot.demo',
    role: 'employee',
    aliases: ['Rahul', 'Speaker 1'],
  },
  {
    id: 'priya',
    name: 'Priya Nair',
    initials: 'PN',
    title: 'UI/UX Designer',
    email: 'priya@huddlepilot.demo',
    role: 'employee',
    aliases: ['Priya', 'Speaker 2'],
  },
  {
    id: 'ananya',
    name: 'Ananya Rao',
    initials: 'AR',
    title: 'Engineering Team Lead',
    email: 'ananya@huddlepilot.demo',
    role: 'team lead',
    aliases: ['Ananya', 'Team Lead', 'Speaker 0'],
  },
  {
    id: 'vikram',
    name: 'Vikram Menon',
    initials: 'VM',
    title: 'HR & Operations Lead',
    email: 'hr@huddlepilot.demo',
    role: 'manager',
    aliases: ['Vikram', 'HR', 'Speaker 3'],
  },
];

export const INITIAL_TASKS: Task[] = [
  // Rahul's 11 tasks (9 pending & overdue, 0 in progress, 2 completed)
  {
    id: 't-1',
    title: 'Also share the API response format and the list of required parameters with me before we connect.',
    assigneeId: 'rahul',
    deadline: '2026-11-30T17:00:00+05:30',
    durationMinutes: 15,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-2',
    title: 'Discuss the API response format with HR and confirm the requirements.',
    assigneeId: 'rahul',
    deadline: '2026-12-01T15:00:00+05:30',
    durationMinutes: 60,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
    calendarSynced: true,
  },
  {
    id: 't-3',
    title: 'Complete the back end API integration.',
    assigneeId: 'rahul',
    deadline: '2026-12-02T17:00:00+05:30',
    durationMinutes: 120,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-4',
    title: 'Discuss the API response format with the HR and confirm the requirements.',
    assigneeId: 'rahul',
    deadline: '2026-12-02T17:00:00+05:30',
    durationMinutes: 60,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-5',
    title: 'Complete the backend API integration.',
    assigneeId: 'rahul',
    deadline: '2026-12-02T17:00:00+05:30',
    durationMinutes: 120,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
    dependsOn: 'Prepare the UI designs and share with backend',
  },
  {
    id: 't-6',
    title: 'Run end-to-end API & UI integration tests',
    assigneeId: 'rahul',
    deadline: '2026-12-03T17:00:00+05:30',
    durationMinutes: 90,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'Sprint Kickoff & API Alignment',
    dependsOn: 'Complete backend API integration',
  },
  {
    id: 't-7',
    title: 'Complete the API testing before 4PM and share the test results with me.',
    assigneeId: 'rahul',
    deadline: '2026-12-03T16:00:00+05:30',
    durationMinutes: 60,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-8',
    title: 'Finalize API documentation & weekly summary',
    assigneeId: 'rahul',
    deadline: '2026-12-04T17:00:00+05:30',
    durationMinutes: 60,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'Sprint Kickoff & API Alignment',
    dependsOn: 'Run end-to-end API & UI integration tests',
  },
  {
    id: 't-9',
    title: 'Once you receive the design, integrate the login page with the back end and complete it evening.',
    assigneeId: 'rahul',
    deadline: '2026-12-04T18:00:00+05:30',
    durationMinutes: 120,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-10',
    title: 'Set up the staging environment variables',
    assigneeId: 'rahul',
    deadline: '2026-11-30T14:00:00+05:30',
    durationMinutes: 30,
    priority: 'Medium',
    status: 'completed',
    fromMeeting: 'Sprint Kickoff & API Alignment',
  },
  {
    id: 't-11',
    title: 'Share the database schema with Priya',
    assigneeId: 'rahul',
    deadline: '2026-12-01T12:00:00+05:30',
    durationMinutes: 15,
    priority: 'Medium',
    status: 'completed',
    fromMeeting: 'New Meeting',
  },

  // Priya's 10 tasks (9 open, 1 completed)
  {
    id: 't-p1',
    title: 'Prepare the UI designs and share with backend',
    assigneeId: 'priya',
    deadline: '2026-12-01T16:00:00+05:30',
    durationMinutes: 90,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
  },
  {
    id: 't-p2',
    title: 'Design high-fidelity login page mockups for mobile and web',
    assigneeId: 'priya',
    deadline: '2026-12-02T14:00:00+05:30',
    durationMinutes: 120,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-p3',
    title: 'Update Figma component tokens to match HuddlePilot palette',
    assigneeId: 'priya',
    deadline: '2026-12-02T18:00:00+05:30',
    durationMinutes: 60,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'Sprint Kickoff & API Alignment',
  },
  {
    id: 't-p4',
    title: 'Review empty-state illustrations for Dashboard and Calendar',
    assigneeId: 'priya',
    deadline: '2026-12-03T12:00:00+05:30',
    durationMinutes: 45,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-p5',
    title: 'Export SVG icon assets for meeting recording modes',
    assigneeId: 'priya',
    deadline: '2026-12-03T15:00:00+05:30',
    durationMinutes: 30,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-p6',
    title: 'Conduct UX accessibility audit on task table contrast ratios',
    assigneeId: 'priya',
    deadline: '2026-12-04T11:00:00+05:30',
    durationMinutes: 60,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
  },
  {
    id: 't-p7',
    title: 'Create interactive prototype for voice shortcut onboarding',
    assigneeId: 'priya',
    deadline: '2026-12-04T17:00:00+05:30',
    durationMinutes: 90,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-p8',
    title: 'Align responsive breakpoints for 1280px sidebar collapse',
    assigneeId: 'priya',
    deadline: '2026-12-05T15:00:00+05:30',
    durationMinutes: 45,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'Sprint Kickoff & API Alignment',
  },
  {
    id: 't-p9',
    title: 'Share updated design specs with Ananya for sprint sign-off',
    assigneeId: 'priya',
    deadline: '2026-12-05T18:00:00+05:30',
    durationMinutes: 30,
    priority: 'Medium',
    status: 'pending',
    fromMeeting: 'New Meeting',
  },
  {
    id: 't-p10',
    title: 'Finalize onboarding typography scale and spacing tokens',
    assigneeId: 'priya',
    deadline: '2026-11-30T16:00:00+05:30',
    durationMinutes: 45,
    priority: 'Medium',
    status: 'completed',
    fromMeeting: 'Sprint Kickoff & API Alignment',
  },

  // Vikram's 1 task (1 open)
  {
    id: 't-v1',
    title: 'Approve HR compliance fields in the employee API schema',
    assigneeId: 'vikram',
    deadline: '2026-12-02T16:00:00+05:30',
    durationMinutes: 30,
    priority: 'High',
    status: 'pending',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
    calendarSynced: true,
  },
];

export const INITIAL_MEETINGS: Meeting[] = [
  {
    id: 'm-1',
    title: 'Backend & UI Sprint Alignment (English)',
    date: '2026-12-01T11:00:00+05:30',
    language: 'English',
    status: 'Confirmed',
    tasksExtractedCount: 3,
    summary:
      'Ananya, Rahul, Priya, and Vikram aligned on the sprint deliverables. Priya will finalize the UI designs first so Rahul can complete the backend API integration. Rahul will also sync with HR (Vikram) at 3:00 PM to confirm the API response format.',
    transcript: [
      {
        id: 'tr-1',
        speaker: 'Speaker 0',
        timestamp: '00:00:12',
        text: 'Good morning everyone. Let us align on the sprint deliverables for this week.',
      },
      {
        id: 'tr-2',
        speaker: 'Speaker 2',
        timestamp: '00:00:28',
        text: 'I will prepare the UI designs for the login and dashboard screens and share them with Rahul by today evening.',
      },
      {
        id: 'tr-3',
        speaker: 'Speaker 1',
        timestamp: '00:00:46',
        text: 'Once I get the designs, I can complete the backend API integration by Wednesday. I also need to discuss the API response format with HR.',
      },
      {
        id: 'tr-4',
        speaker: 'Speaker 3',
        timestamp: '00:01:05',
        text: 'Sure Rahul, let us meet today at 3 PM for the HR API Requirements Sync and lock down those fields.',
      },
    ],
    extractedTasks: [
      {
        id: 'et-1',
        title: 'Discuss the API response format with HR and confirm the requirements.',
        assigneeId: 'rahul',
        deadline: '2026-12-01T15:00:00+05:30',
        durationMinutes: 60,
        priority: 'High',
        status: 'confirmed',
      },
      {
        id: 'et-2',
        title: 'Prepare the UI designs and share with backend',
        assigneeId: 'priya',
        deadline: '2026-12-01T16:00:00+05:30',
        durationMinutes: 90,
        priority: 'High',
        status: 'confirmed',
      },
      {
        id: 'et-3',
        title: 'Complete the backend API integration.',
        assigneeId: 'rahul',
        deadline: '2026-12-02T17:00:00+05:30',
        durationMinutes: 120,
        priority: 'High',
        status: 'confirmed',
      },
    ],
  },
  {
    id: 'm-2',
    title: 'New Meeting',
    date: '2026-12-01T14:00:00+05:30',
    language: 'Auto / Mixed Multilingual',
    status: 'Needs review',
    tasksExtractedCount: 0,
    summary:
      'Brief ad-hoc check-in between engineering and design regarding staging credentials and environment setup. No formal action items were extracted automatically.',
    transcript: [
      {
        id: 'tr-21',
        speaker: 'Speaker 1',
        timestamp: '00:00:08',
        text: 'Just checking if the staging environment variables are working for everyone.',
      },
      {
        id: 'tr-22',
        speaker: 'Speaker 2',
        timestamp: '00:00:19',
        text: 'Yes, staging looks good on my end. Let us keep monitoring it.',
      },
    ],
    extractedTasks: [],
  },
  {
    id: 'm-3',
    title: 'New Meeting',
    date: '2026-12-01T16:00:00+05:30',
    language: 'English',
    status: 'Confirmed',
    tasksExtractedCount: 6,
    summary:
      'Detailed API contract and testing review. Action items cover sharing API response formats, completing backend integration, running API testing before 4 PM, and integrating the login page.',
    transcript: [
      {
        id: 'tr-31',
        speaker: 'Speaker 0',
        timestamp: '00:00:10',
        text: 'Rahul, please share the API response format and required parameters before connecting.',
      },
      {
        id: 'tr-32',
        speaker: 'Speaker 1',
        timestamp: '00:00:34',
        text: 'Got it. I will also complete the API testing before 4 PM on Thursday and share the test results.',
      },
    ],
    extractedTasks: [
      {
        id: 'et-31',
        title: 'Also share the API response format and the list of required parameters with me before we connect.',
        assigneeId: 'rahul',
        deadline: '2026-11-30T17:00:00+05:30',
        durationMinutes: 15,
        priority: 'Medium',
        status: 'confirmed',
      },
      {
        id: 'et-32',
        title: 'Complete the back end API integration.',
        assigneeId: 'rahul',
        deadline: '2026-12-02T17:00:00+05:30',
        durationMinutes: 120,
        priority: 'High',
        status: 'confirmed',
      },
    ],
  },
  {
    id: 'm-4',
    title: 'New Meeting',
    date: '2026-12-01T17:30:00+05:30',
    language: 'English',
    status: 'Confirmed',
    tasksExtractedCount: 2,
    summary:
      'End-of-day handoff sync covering database schema sharing with Priya and login page integration once UI assets arrive.',
    transcript: [
      {
        id: 'tr-41',
        speaker: 'Speaker 1',
        timestamp: '00:00:15',
        text: 'I have shared the database schema with Priya and will integrate the login page once the final design lands.',
      },
      {
        id: 'tr-42',
        speaker: 'Speaker 2',
        timestamp: '00:00:29',
        text: 'Thanks Rahul, I am wrapping up the login mockups now.',
      },
    ],
    extractedTasks: [
      {
        id: 'et-41',
        title: 'Share the database schema with Priya',
        assigneeId: 'rahul',
        deadline: '2026-12-01T12:00:00+05:30',
        durationMinutes: 15,
        priority: 'Medium',
        status: 'confirmed',
      },
      {
        id: 'et-42',
        title: 'Once you receive the design, integrate the login page with the back end and complete it evening.',
        assigneeId: 'rahul',
        deadline: '2026-12-04T18:00:00+05:30',
        durationMinutes: 120,
        priority: 'Medium',
        status: 'confirmed',
      },
    ],
  },
];

export const INITIAL_EVENTS: CalendarEvent[] = [
  {
    id: 'ev-1',
    title: 'HR API Requirements Sync',
    date: '2026-12-01',
    startTime: '15:00',
    endTime: '15:45',
    source: 'huddlepilot',
    status: 'Completed',
    attendees: ['Rahul Sharma', 'Priya Nair', 'Vikram Menon (HR)'],
    location: 'Google Meet',
    description: 'Confirm API response format and HR compliance parameters.',
  },
  {
    id: 'ev-2',
    title: 'Sync with Engineering & Design',
    date: '2026-12-01',
    startTime: '15:00',
    endTime: '15:30',
    source: 'google',
    status: 'Confirmed',
    attendees: ['Rahul Sharma', 'Ananya Rao'],
    location: 'Google Meet',
  },
  {
    id: 'ev-3',
    title: 'Deadline: API Schema Sign-off',
    date: '2026-12-01',
    startTime: '15:00',
    endTime: '16:00',
    source: 'google',
    status: 'Confirmed',
    attendees: ['Rahul Sharma', 'Vikram Menon (HR)'],
    location: 'HuddlePilot Tracker',
  },
  {
    id: 'ev-4',
    title: 'Sprint Kickoff & API Alignment',
    date: '2026-12-02',
    startTime: '11:00',
    endTime: '11:45',
    source: 'huddlepilot',
    status: 'Confirmed',
    attendees: ['Ananya Rao', 'Rahul Sharma', 'Priya Nair'],
    location: 'Google Meet',
  },
];

export const INITIAL_FOLLOW_UPS: FollowUpSuggestion[] = [
  {
    id: 'fu-1',
    title: 'API Integration & QA Sign-off Review',
    fromMeeting: 'Backend & UI Sprint Alignment (English)',
    suggestedDate: '2026-12-14',
    startTime: '11:00',
    endTime: '11:30',
    attendees: ['Rahul Sharma', 'Priya Nair', 'Ananya Rao'],
    addedToCalendar: false,
  },
  {
    id: 'fu-2',
    title: 'HR Response Format Final Verification',
    fromMeeting: 'New Meeting',
    suggestedDate: '2026-12-15',
    startTime: '15:00',
    endTime: '15:30',
    attendees: ['Rahul Sharma', 'Vikram Menon'],
    addedToCalendar: false,
  },
];

export const DEFAULT_SHORTCUT: ShortcutConfig = {
  code: 'Space',
  ctrl: true,
  alt: false,
  shift: false,
  meta: false,
  label: 'Ctrl + Space',
  keys: ['Ctrl', 'Space'],
  mode: 'hold',
  soundCue: true,
  showFloatingRecorder: true,
  autoSend: true,
};

export const INITIAL_SETTINGS: UserSettings = {
  workdayStart: '09:00',
  workdayEnd: '17:00',
  timezone: 'Asia/Kolkata (IST)',
  workingDays: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'],
  shortcut: DEFAULT_SHORTCUT,
  preferredLanguage: 'en-IN',
  advanceReminderMinutes: 15,
  voiceVolume: 90,
  enableSpokenReminders: true,
  enableMotivationalMessages: true,
  enableDesktopNotifications: true,
  googleAccountConnected: false,
  googleAccountEmail: 'rahul@huddlepilot.demo',
};

export const INITIAL_MESSAGES: ChatMessage[] = [
  {
    id: 'msg-welcome',
    role: 'assistant',
    content:
      'Hello! Speak or type in English, Kannada, Hindi, Tamil, Telugu, or mixed workplace speech to manage tasks, check availability, or schedule Google Calendar meetings.',
    language: 'en-IN',
    timestamp: '2026-12-13T09:00:00+05:30',
  },
];

export const MOCK_REMINDERS: ReminderItem[] = [
  {
    id: 'rem-1',
    title: 'Overdue: Complete the backend API integration.',
    timeLabel: 'Due Wed, 2 Dec',
    type: 'overdue',
  },
  {
    id: 'rem-2',
    title: 'Daily wrap-up at 5:00 PM',
    timeLabel: 'Today, 5:00 PM IST',
    type: 'daily',
  },
  {
    id: 'rem-3',
    title: 'HR API Requirements Sync follow-up',
    timeLabel: 'Action item pending',
    type: 'meeting',
  },
];

export const TRY_SAYING_CHIPS = [
  'Schedule a project review meeting tomorrow at 10 AM',
  'Am I free today at 3 PM?',
  'ನಾಳೆ ಬೆಳಿಗ್ಗೆ 10 ಗಂಟೆಗೆ ಪ್ರಾಜೆಕ್ಟ್ ಮೀಟಿಂಗ್ ಶೆಡ್ಯೂಲ್ ಮಾಡು.',
  'कल project deployment है, Rahul को task assign कर दो।',
  'What are my overdue tasks?',
];
