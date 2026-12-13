import { apiRequest } from './client';

export interface BackendTeam {
  id: string;
  name: string;
  description: string | null;
  organization_name: string | null;
  created_by: string;
  created_at: string;
}

export interface BackendTeamMember {
  id: string;
  team_id: string;
  user_id: string;
  full_name: string;
  email: string;
  role: string;
  joined_at: string;
  is_active: boolean;
}

export async function listTeams(): Promise<BackendTeam[]> {
  return apiRequest<BackendTeam[]>('/teams');
}

export async function createTeam(payload: {
  name: string;
  description?: string;
  organization_name?: string;
}): Promise<BackendTeam> {
  return apiRequest<BackendTeam>('/teams', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateTeam(
  teamId: string,
  payload: { name?: string; description?: string; organization_name?: string }
): Promise<BackendTeam> {
  return apiRequest<BackendTeam>(`/teams/${teamId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function listTeamMembers(teamId: string): Promise<BackendTeamMember[]> {
  return apiRequest<BackendTeamMember[]>(`/teams/${teamId}/members`);
}

export async function addTeamMember(
  teamId: string,
  payload: { user_id: string; role?: 'ADMIN_HR' | 'TEAM_LEAD' | 'EMPLOYEE' }
): Promise<BackendTeamMember> {
  return apiRequest<BackendTeamMember>(`/teams/${teamId}/members`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function removeTeamMember(teamId: string, userId: string): Promise<void> {
  await apiRequest(`/teams/${teamId}/members/${userId}`, {
    method: 'DELETE',
  });
}
