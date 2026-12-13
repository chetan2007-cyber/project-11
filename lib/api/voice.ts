import { apiRequest } from './client';

export interface VoiceCommandResult {
  session_id: string;
  intent: string;
  confidence: number;
  language: string;
  status: string;
  response_text: string;
  data: Record<string, unknown>;
}

export async function sendVoiceCommand(payload: {
  text: string;
  language?: 'en' | 'kn';
  session_id?: string;
  confirmed?: boolean;
}): Promise<VoiceCommandResult> {
  return apiRequest<VoiceCommandResult>('/voice/command', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function transcribeVoiceAudio(
  file: Blob,
  filename = 'voice.webm',
  languageHint?: string
): Promise<{ transcript: string; detected_language: string }> {
  const form = new FormData();
  form.append('file', file, filename);
  const q = languageHint ? `?language_hint=${encodeURIComponent(languageHint)}` : '';
  return apiRequest(`/voice/transcribe${q}`, {
    method: 'POST',
    isFormData: true,
    body: form,
  });
}

export async function synthesizeSpeech(
  text: string,
  language: 'en' | 'kn' = 'en'
): Promise<{ provider: string; audio_base64: string | null; text: string }> {
  return apiRequest('/voice/synthesize', {
    method: 'POST',
    body: JSON.stringify({ text, language }),
  });
}
