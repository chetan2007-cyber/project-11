import {
  CalendarEvent,
  INITIAL_EVENTS,
  INITIAL_MEETINGS,
  INITIAL_TASKS,
  INITIAL_TEAM,
  Meeting,
  Task,
  TeamMember,
} from './mock-data';

function delay(ms?: number): Promise<void> {
  const wait = ms ?? 320 + Math.floor(Math.random() * 250);
  return new Promise((resolve) => setTimeout(resolve, wait));
}

export async function fetchDashboardSnapshot(): Promise<{
  tasks: Task[];
  meetings: Meeting[];
  events: CalendarEvent[];
  team: TeamMember[];
}> {
  await delay(380);
  return {
    tasks: INITIAL_TASKS,
    meetings: INITIAL_MEETINGS,
    events: INITIAL_EVENTS,
    team: INITIAL_TEAM,
  };
}

export async function syncGoogleSheetTracker(): Promise<{ updatedRows: number }> {
  await delay(500);
  return { updatedRows: 22 };
}

export async function syncDeadlinesToCalendar(count: number): Promise<{ syncedCount: number }> {
  await delay(520);
  return { syncedCount: count };
}

export async function connectGoogleAccount(email: string): Promise<{ email: string }> {
  await delay(550);
  return { email };
}

export async function processMeetingAudio(params: {
  title: string;
  language: string;
  sampleName?: string;
}): Promise<Omit<Meeting, 'id'>> {
  // Called during the 3-step mock pipeline
  await delay(450);
  const nowIso = new Date().toISOString();
  const title = params.sampleName || params.title || 'New Meeting';

  if (title.includes('Kannada')) {
    return {
      title,
      date: nowIso,
      language: 'Kannada (Mixed)',
      status: 'Needs review',
      tasksExtractedCount: 2,
      summary:
        'Daily standup in Kannada-English mixed speech. Rahul is completing the backend auth endpoints today and Priya will share the responsive calendar UI tokens.',
      transcript: [
        {
          id: `tr-${Date.now()}-1`,
          speaker: 'Speaker 0',
          timestamp: '00:00:08',
          text: 'Good morning! ನಿನ್ನೆ ಕೆಲಸ ಎಲ್ಲಿಗೆ ಬಂತು, Rahul?',
        },
        {
          id: `tr-${Date.now()}-2`,
          speaker: 'Speaker 1',
          timestamp: '00:00:22',
          text: 'API integration almost ಮುಗಿದಿದೆ, ಇವತ್ತು ಸಂಜೆ ಒಳಗೆ PR raise ಮಾಡ್ತೀನಿ.',
        },
        {
          id: `tr-${Date.now()}-3`,
          speaker: 'Speaker 2',
          timestamp: '00:00:39',
          text: 'ನಾನು Figma components update ಮಾಡಿದ್ದೀನಿ, link share ಮಾಡ್ತೀನಿ.',
        },
      ],
      extractedTasks: [
        {
          id: `et-${Date.now()}-1`,
          title: 'Raise PR for backend API integration endpoints by evening',
          assigneeId: 'rahul',
          deadline: nowIso,
          durationMinutes: 60,
          priority: 'High',
          status: 'pending',
        },
        {
          id: `et-${Date.now()}-2`,
          title: 'Share updated Figma component link with engineering',
          assigneeId: 'priya',
          deadline: nowIso,
          durationMinutes: 20,
          priority: 'Medium',
          status: 'pending',
        },
      ],
    };
  }

  if (title.includes('Hindi')) {
    return {
      title,
      date: nowIso,
      language: 'Hindi (Mixed)',
      status: 'Needs review',
      tasksExtractedCount: 2,
      summary:
        'HR & Engineering sync in Hindi-English mixed speech regarding onboarding checklist API fields and policy document review.',
      transcript: [
        {
          id: `tr-${Date.now()}-1`,
          speaker: 'Speaker 3',
          timestamp: '00:00:11',
          text: 'Rahul, onboarding API में employee joining date field भी add करना है.',
        },
        {
          id: `tr-${Date.now()}-2`,
          speaker: 'Speaker 1',
          timestamp: '00:00:27',
          text: 'ठीक है Vikram, मैं आज schema update करके आपको test payload भेजता हूँ.',
        },
      ],
      extractedTasks: [
        {
          id: `et-${Date.now()}-1`,
          title: 'Add employee joining date field to onboarding API schema',
          assigneeId: 'rahul',
          deadline: nowIso,
          durationMinutes: 45,
          priority: 'High',
          status: 'pending',
        },
        {
          id: `et-${Date.now()}-2`,
          title: 'Verify updated HR onboarding test payload',
          assigneeId: 'vikram',
          deadline: nowIso,
          durationMinutes: 30,
          priority: 'Medium',
          status: 'pending',
        },
      ],
    };
  }

  return {
    title,
    date: nowIso,
    language: params.language || 'English',
    status: 'Needs review',
    tasksExtractedCount: 2,
    summary:
      'Team reviewed current sprint blockers, confirmed API contract milestones, and assigned follow-up validation tasks before the weekly demo.',
    transcript: [
      {
        id: `tr-${Date.now()}-1`,
        speaker: 'Speaker 0',
        timestamp: '00:00:10',
        text: 'Let us review our remaining items for this sprint and confirm owners.',
      },
      {
        id: `tr-${Date.now()}-2`,
        speaker: 'Speaker 1',
        timestamp: '00:00:26',
        text: 'I will finalize the API error handling and share test logs with the team.',
      },
      {
        id: `tr-${Date.now()}-3`,
        speaker: 'Speaker 2',
        timestamp: '00:00:44',
        text: 'I will polish the empty states and hand off the final assets today.',
      },
    ],
    extractedTasks: [
      {
        id: `et-${Date.now()}-1`,
        title: 'Finalize API error handling and share test logs',
        assigneeId: 'rahul',
        deadline: nowIso,
        durationMinutes: 60,
        priority: 'High',
        status: 'pending',
      },
      {
        id: `et-${Date.now()}-2`,
        title: 'Polish empty states and hand off final UI assets',
        assigneeId: 'priya',
        deadline: nowIso,
        durationMinutes: 45,
        priority: 'Medium',
        status: 'pending',
      },
    ],
  };
}
