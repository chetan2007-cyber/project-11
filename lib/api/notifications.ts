import { apiRequest } from './client';

export interface BackendNotification {
  id: string;
  user_id: string;
  team_id: string | null;
  notification_type: string;
  title: string;
  message: string;
  language: string;
  scheduled_at: string | null;
  delivered_at: string | null;
  read_at: string | null;
  delivery_status: string;
  metadata_json: Record<string, unknown> | null;
}

export async function listNotifications(unreadOnly = false): Promise<{
  items: BackendNotification[];
  total: number;
}> {
  return apiRequest(`/notifications?unread_only=${unreadOnly}&page_size=30`);
}

export async function markNotificationRead(id: string): Promise<BackendNotification> {
  return apiRequest<BackendNotification>(`/notifications/${id}/read`, {
    method: 'PATCH',
  });
}

export async function listIntegrations(): Promise<
  Array<{
    id: string;
    provider: 'GOOGLE' | 'MICROSOFT';
    connection_status: string;
    external_account_email: string | null;
    scopes: string[];
  }>
> {
  return apiRequest('/integrations');
}

export async function getGoogleConnectUrl(): Promise<{ authorization_url: string; state: string }> {
  return apiRequest('/integrations/google/connect');
}

export async function getMicrosoftConnectUrl(): Promise<{ authorization_url: string; state: string }> {
  return apiRequest('/integrations/microsoft/connect');
}

export async function disconnectIntegration(provider: 'GOOGLE' | 'MICROSOFT'): Promise<void> {
  await apiRequest(`/integrations/${provider}`, { method: 'DELETE' });
}
