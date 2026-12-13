import { apiRequest } from './client';

export async function getDailyPlanner(targetDate?: string): Promise<Record<string, unknown>> {
  const q = targetDate ? `?target_date=${encodeURIComponent(targetDate)}` : '';
  return apiRequest(`/planner/daily${q}`);
}

export async function getWeeklyPlanner(referenceDate?: string): Promise<Record<string, unknown>> {
  const q = referenceDate ? `?reference_date=${encodeURIComponent(referenceDate)}` : '';
  return apiRequest(`/planner/weekly${q}`);
}

export async function scheduleTaskSlot(
  taskId: string,
  scheduledStart: string,
  scheduledEnd: string,
  overrideConflicts = false
): Promise<unknown> {
  return apiRequest(`/planner/tasks/${taskId}/schedule`, {
    method: 'PATCH',
    body: JSON.stringify({
      scheduled_start: scheduledStart,
      scheduled_end: scheduledEnd,
      override_conflicts: overrideConflicts,
    }),
  });
}
