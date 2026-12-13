import { apiRequest } from './client';
import { BackendTask } from './tasks';

export interface BackendMeeting {
  id: string;
  team_id: string;
  title: string;
  description: string | null;
  meeting_type: 'ONLINE' | 'OFFLINE';
  source: string;
  started_at: string | null;
  ended_at: string | null;
  recording_url: string | null;
  processing_status: string;
  summary: string | null;
  analysis_metadata: Record<string, unknown> | null;
  language: string;
  created_by: string;
  created_at: string;
}

export interface BackendTranscriptSegment {
  id: string;
  meeting_id: string;
  participant_id: string | null;
  speaker_id: string;
  start_time: number;
  end_time: number;
  original_text: string;
  normalized_text: string | null;
  language: string;
  confidence: number;
  created_at: string;
}

export async function listMeetings(teamId?: string): Promise<{ items: BackendMeeting[]; total: number }> {
  const q = teamId ? `?team_id=${encodeURIComponent(teamId)}&page_size=50` : '?page_size=50';
  return apiRequest(`/meetings${q}`);
}

export async function createMeeting(payload: {
  team_id: string;
  title: string;
  description?: string;
  meeting_type?: 'ONLINE' | 'OFFLINE';
  source?: 'TEAMS' | 'GOOGLE_MEET' | 'MANUAL_UPLOAD';
  language?: 'en' | 'kn' | 'kn-en';
  started_at?: string;
}): Promise<BackendMeeting> {
  return apiRequest<BackendMeeting>('/meetings', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function recordConsent(
  meetingId: string,
  consent_status: 'GRANTED' | 'WITHDRAWN' | 'DECLINED' = 'GRANTED'
): Promise<unknown> {
  return apiRequest(`/meetings/${meetingId}/consent`, {
    method: 'POST',
    body: JSON.stringify({ consent_status, consent_method: 'IN_APP' }),
  });
}

export async function uploadMeetingAudio(
  meetingId: string,
  file: Blob,
  filename: string,
  processSync = true
): Promise<{ meeting_id: string; job_id: string; processing_status: string }> {
  const form = new FormData();
  form.append('file', file, filename);
  return apiRequest(`/meetings/${meetingId}/audio?process_sync=${processSync}`, {
    method: 'POST',
    isFormData: true,
    body: form,
  });
}

export async function getMeetingTranscript(meetingId: string): Promise<{ segments: BackendTranscriptSegment[] }> {
  return apiRequest(`/meetings/${meetingId}/transcript`);
}

export async function getMeetingSummary(meetingId: string): Promise<{
  meeting_id: string;
  summary: string | null;
  analysis: Record<string, unknown>;
}> {
  return apiRequest(`/meetings/${meetingId}/summary`);
}

export async function listReviewTasks(meetingId: string): Promise<BackendTask[]> {
  return apiRequest<BackendTask[]>(`/meetings/${meetingId}/tasks/review`);
}

export async function patchReviewTask(
  meetingId: string,
  taskId: string,
  patch: Record<string, unknown>
): Promise<BackendTask> {
  return apiRequest<BackendTask>(`/meetings/${meetingId}/tasks/${taskId}/review`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
}

export async function confirmMeetingTasks(
  meetingId: string,
  taskIds: string[],
  syncToCalendar = false
): Promise<BackendTask[]> {
  return apiRequest<BackendTask[]>(`/meetings/${meetingId}/tasks/confirm`, {
    method: 'POST',
    body: JSON.stringify({ task_ids: taskIds, sync_to_calendar: syncToCalendar }),
  });
}

export async function rejectMeetingTasks(meetingId: string, taskIds: string[]): Promise<BackendTask[]> {
  return apiRequest<BackendTask[]>(`/meetings/${meetingId}/tasks/reject`, {
    method: 'POST',
    body: JSON.stringify({ task_ids: taskIds }),
  });
}

export async function scheduleMeeting(payload: {
  prompt?: string;
  team_id?: string;
  title?: string;
  start_time?: string;
  duration_minutes?: number;
  timezone?: string;
  meeting_type?: 'ONLINE' | 'OFFLINE';
  include_entire_team?: boolean;
  auto_select_alternative?: boolean;
  sync_external?: boolean;
  confirm?: boolean;
}): Promise<Record<string, unknown>> {
  return apiRequest('/meetings/schedule', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getMeetingSyncStatus(meetingId: string): Promise<Array<Record<string, unknown>>> {
  return apiRequest(`/meetings/${meetingId}/sync-status`);
}

export async function getPresenterBrief(meetingId: string): Promise<Record<string, unknown>> {
  return apiRequest(`/meetings/${meetingId}/presenter-brief`);
}
