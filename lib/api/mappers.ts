import {
  CalendarEvent,
  ExtractedTask,
  Meeting,
  Task,
  TaskPriority,
  TaskStatus,
  TeamMember,
} from '@/lib/mock-data';
import { getInitials } from '@/lib/format';
import { BackendMeeting, BackendTranscriptSegment } from './meetings';
import { BackendTask } from './tasks';
import { BackendTeamMember } from './teams';

export function mapPriorityToFrontend(p: string): TaskPriority {
  const upper = p.toUpperCase();
  if (upper === 'HIGH' || upper === 'URGENT') return 'High';
  if (upper === 'LOW') return 'Low';
  return 'Medium';
}

export function mapPriorityToBackend(p: TaskPriority): 'HIGH' | 'MEDIUM' | 'LOW' {
  if (p === 'High') return 'HIGH';
  if (p === 'Low') return 'LOW';
  return 'MEDIUM';
}

export function mapTaskStatusToFrontend(s: string): TaskStatus {
  const upper = s.toUpperCase();
  if (upper === 'COMPLETED') return 'completed';
  if (upper === 'IN_PROGRESS') return 'in_progress';
  return 'pending';
}

export function mapTaskStatusToBackend(s: TaskStatus): 'ASSIGNED' | 'IN_PROGRESS' | 'COMPLETED' {
  if (s === 'completed') return 'COMPLETED';
  if (s === 'in_progress') return 'IN_PROGRESS';
  return 'ASSIGNED';
}

export function mapBackendTask(t: BackendTask, meetingTitleMap: Record<string, string> = {}): Task {
  return {
    id: t.id,
    title: t.title,
    description: t.description || undefined,
    assigneeId: t.primary_assignee_id || t.created_by,
    deadline: t.deadline || t.scheduled_end || t.created_at,
    durationMinutes: t.estimated_duration || 45,
    priority: mapPriorityToFrontend(t.priority),
    status: mapTaskStatusToFrontend(t.status),
    fromMeeting: (t.meeting_id && meetingTitleMap[t.meeting_id]) || 'Direct Task',
    calendarSynced: false,
  };
}

export function mapBackendExtractedTask(t: BackendTask): ExtractedTask {
  let status: 'pending' | 'confirmed' | 'discarded' = 'pending';
  if (t.review_status === 'APPROVED') status = 'confirmed';
  if (t.review_status === 'REJECTED') status = 'discarded';
  return {
    id: t.id,
    title: t.title,
    assigneeId: t.primary_assignee_id || t.created_by,
    deadline: t.deadline || t.created_at,
    durationMinutes: t.estimated_duration || 45,
    priority: mapPriorityToFrontend(t.priority),
    status,
  };
}

export function mapBackendMember(m: BackendTeamMember): TeamMember {
  let role: TeamMember['role'] = 'employee';
  if (m.role === 'ADMIN_HR') role = 'manager';
  else if (m.role === 'TEAM_LEAD') role = 'team lead';
  return {
    id: m.user_id,
    name: m.full_name,
    initials: getInitials(m.full_name),
    title: m.role.replace('_', ' '),
    email: m.email,
    role,
    aliases: [m.full_name.split(' ')[0]],
  };
}

export function mapBackendMeeting(
  m: BackendMeeting,
  segments: BackendTranscriptSegment[] = [],
  reviewTasks: BackendTask[] = []
): Meeting {
  const formatSec = (sec: number) => {
    const mins = Math.floor(sec / 60);
    const rem = Math.floor(sec % 60);
    return `00:${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
  };

  return {
    id: m.id,
    title: m.title,
    date: m.started_at || m.created_at,
    language:
      m.language === 'kn-en'
        ? 'Kannada (Mixed)'
        : m.language === 'kn'
          ? 'Kannada'
          : 'English',
    status: m.processing_status === 'COMPLETED' ? 'Confirmed' : 'Needs review',
    tasksExtractedCount: reviewTasks.length,
    summary: m.summary || 'Processing meeting summary...',
    transcript: segments.map((s) => ({
      id: s.id,
      speaker: s.speaker_id,
      timestamp: formatSec(s.start_time),
      text: s.original_text,
    })),
    extractedTasks: reviewTasks.map(mapBackendExtractedTask),
  };
}

export function mapMeetingToCalendarEvent(m: BackendMeeting): CalendarEvent | null {
  if (!m.started_at) return null;
  const start = new Date(m.started_at);
  const end = m.ended_at ? new Date(m.ended_at) : new Date(start.getTime() + 30 * 60000);
  const hhmm = (d: Date) =>
    `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  return {
    id: `mtg-${m.id}`,
    title: m.title,
    date: start.toISOString().slice(0, 10),
    startTime: hhmm(start),
    endTime: hhmm(end),
    source: m.source === 'GOOGLE_MEET' ? 'google' : 'huddlepilot',
    status: m.processing_status === 'CANCELLED' ? 'Tentative' : 'Confirmed',
    attendees: [],
    location: m.meeting_type === 'ONLINE' ? m.source : 'Conference Room',
    description: m.summary || m.description || undefined,
  };
}
