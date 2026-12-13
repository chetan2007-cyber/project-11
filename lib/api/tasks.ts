import { apiRequest } from './client';

export interface BackendTask {
  id: string;
  team_id: string;
  meeting_id: string | null;
  title: string;
  description: string | null;
  created_by: string;
  primary_assignee_id: string | null;
  status: 'PENDING_REVIEW' | 'ASSIGNED' | 'IN_PROGRESS' | 'BLOCKED' | 'COMPLETED' | 'CANCELLED';
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  deadline: string | null;
  estimated_duration: number | null;
  scheduled_start: string | null;
  scheduled_end: string | null;
  task_type: string;
  extraction_confidence: number | null;
  review_status: 'PENDING' | 'APPROVED' | 'REJECTED';
  version: number;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export async function listTasks(params?: {
  team_id?: string;
  status?: string;
  assigned_to_me?: boolean;
}): Promise<{ items: BackendTask[]; total: number }> {
  const qs = new URLSearchParams({ page_size: '100' });
  if (params?.team_id) qs.set('team_id', params.team_id);
  if (params?.status) qs.set('status', params.status);
  if (params?.assigned_to_me) qs.set('assigned_to_me', 'true');
  return apiRequest(`/tasks?${qs.toString()}`);
}

export async function createTask(payload: {
  team_id: string;
  title: string;
  description?: string;
  primary_assignee_id?: string;
  priority?: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  deadline?: string;
  estimated_duration?: number;
}): Promise<BackendTask> {
  return apiRequest<BackendTask>('/tasks', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateTask(
  taskId: string,
  patch: Record<string, unknown>
): Promise<BackendTask> {
  return apiRequest<BackendTask>(`/tasks/${taskId}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
}

export async function deleteTask(taskId: string): Promise<void> {
  await apiRequest(`/tasks/${taskId}`, {
    method: 'DELETE',
  });
}

export async function completeTask(taskId: string): Promise<{
  task: BackendTask;
  fully_completed: boolean;
  unlocked_tasks: BackendTask[];
  next_task: BackendTask | null;
}> {
  return apiRequest(`/tasks/${taskId}/complete`, {
    method: 'POST',
  });
}
