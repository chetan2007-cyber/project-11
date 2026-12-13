import { apiRequest, clearTokens, setTokens } from './client';

export interface BackendUser {
  id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  timezone: string;
  shift_start_time?: string;
  logoff_time?: string;
  working_days?: number[];
  notification_preferences?: Record<string, boolean>;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthResponse {
  user: BackendUser;
  tokens: AuthTokens;
}

export async function registerUser(payload: {
  full_name: string;
  email: string;
  password: string;
  preferred_language?: 'en' | 'kn';
  timezone?: string;
}): Promise<AuthResponse> {
  const data = await apiRequest<AuthResponse>('/auth/register', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify(payload),
  });
  setTokens(data.tokens.access_token, data.tokens.refresh_token);
  return data;
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const data = await apiRequest<AuthResponse>('/auth/login', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify(payload),
  });
  setTokens(data.tokens.access_token, data.tokens.refresh_token);
  return data;
}

export async function logoutUser(refreshToken?: string | null): Promise<void> {
  try {
    await apiRequest('/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken || null, revoke_all: false }),
    });
  } finally {
    clearTokens();
  }
}

export async function getCurrentUser(): Promise<BackendUser> {
  return apiRequest<BackendUser>('/users/me');
}

export async function updateMyProfile(patch: Record<string, unknown>): Promise<BackendUser> {
  return apiRequest<BackendUser>('/users/me', {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
}

export async function forgotPassword(email: string): Promise<{ email: string; reset_token?: string }> {
  return apiRequest('/auth/forgot-password', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify({ email }),
  });
}

export async function resetPassword(resetToken: string, newPassword: string): Promise<void> {
  await apiRequest('/auth/reset-password', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify({ reset_token: resetToken, new_password: newPassword }),
  });
}
