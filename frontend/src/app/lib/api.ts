import type {
  DashboardResponse,
  Feedback,
  HistoryResponse,
  InterviewSession,
  InterviewStartPayload,
  InterviewStartResponse,
  ReviewResponse,
  SendMessageResponse,
  SettingsResponse,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options?.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  getDashboard: () => request<DashboardResponse>('/dashboard'),
  getHistory: () => request<HistoryResponse>('/history'),
  getReview: () => request<ReviewResponse>('/review'),
  getSettings: () => request<SettingsResponse>('/settings'),
  updateSettings: (body: SettingsResponse) => request<SettingsResponse>('/settings', { method: 'PUT', body: JSON.stringify(body) }),
  startInterview: (payload: InterviewStartPayload) => request<InterviewStartResponse>('/interviews/start', { method: 'POST', body: JSON.stringify(payload) }),
  getInterview: (id: string) => request<InterviewSession>(`/interviews/${id}`),
  sendMessage: (id: string, content: string, code: string, language: string) => request<SendMessageResponse>(`/interviews/${id}/messages`, { method: 'POST', body: JSON.stringify({ content, code, language }) }),
  askHint: (id: string) => request<SendMessageResponse>(`/interviews/${id}/hint`, { method: 'POST' }),
  finishInterview: (id: string) => request<{ feedback: Feedback; sessionId: number }>(`/interviews/${id}/finish`, { method: 'POST' }),
  getFeedback: (id: string) => request<Feedback>(`/interviews/${id}/feedback`),
  markReview: (id: string) => request<{ success: boolean }>(`/interviews/${id}/mark-review`, { method: 'POST' }),
};
