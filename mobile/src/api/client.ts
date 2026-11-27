/**
 * ClaimBridge API client.
 * Talks to Django REST API at apiBaseUrl (from app.json extra or env).
 */
import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import Constants from 'expo-constants';

const API_BASE_URL =
  (Constants.expoConfig?.extra as any)?.apiBaseUrl ||
  (Platform.OS === 'web' ? 'http://localhost:8000/api' : 'http://10.0.2.2:8000/api');

const TENANT_SLUG =
  (Constants.expoConfig?.extra as any)?.tenantSlug || 'claimbridge-hq';

const ACCESS_KEY = 'cb_access';
const REFRESH_KEY = 'cb_refresh';

class ClaimBridgeAPI {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
        'X-Tenant-Slug': TENANT_SLUG,
      },
    });

    // Request interceptor: attach token
    this.client.interceptors.request.use(async (config) => {
      const token = await SecureStore.getItemAsync(ACCESS_KEY);
      if (token && config.headers) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Response interceptor: refresh on 401
    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const original = error.config;
        if (error.response?.status === 401 && !original._retry) {
          original._retry = true;
          const refreshed = await this.refreshToken();
          if (refreshed) {
            const token = await SecureStore.getItemAsync(ACCESS_KEY);
            original.headers.Authorization = `Bearer ${token}`;
            return this.client(original);
          }
        }
        return Promise.reject(error);
      },
    );
  }

  async setTokens(access: string, refresh: string) {
    await SecureStore.setItemAsync(ACCESS_KEY, access);
    await SecureStore.setItemAsync(REFRESH_KEY, refresh);
  }

  async clearTokens() {
    await SecureStore.deleteItemAsync(ACCESS_KEY);
    await SecureStore.deleteItemAsync(REFRESH_KEY);
  }

  async hasToken(): Promise<boolean> {
    const token = await SecureStore.getItemAsync(ACCESS_KEY);
    return !!token;
  }

  async refreshToken(): Promise<boolean> {
    try {
      const refresh = await SecureStore.getItemAsync(REFRESH_KEY);
      if (!refresh) return false;
      const r = await axios.post(`${API_BASE_URL}/auth/refresh`, { refresh }, {
        headers: { 'X-Tenant-Slug': TENANT_SLUG, 'Content-Type': 'application/json' },
      });
      await this.setTokens(r.data.access, r.data.refresh);
      return true;
    } catch {
      await this.clearTokens();
      return false;
    }
  }

  // ----- Auth -----
  async requestOtp(phone: string, purpose: string = 'login') {
    return this.client.post('/auth/otp/request', { phone, purpose });
  }

  async verifyOtp(phone: string, code: string, purpose: string = 'login') {
    return this.client.post('/auth/otp/verify', { phone, code, purpose });
  }

  async onboard(payload: { phone: string; first_name: string; last_name?: string; email?: string; preferred_language?: string }) {
    return this.client.post('/auth/onboard', payload);
  }

  async me() {
    return this.client.get('/auth/me');
  }

  async logout(refresh: string) {
    return this.client.post('/auth/logout', { refresh });
  }

  // ----- Services -----
  async listServices() {
    return this.client.get('/services/categories/?page_size=50');
  }

  // ----- Cases -----
  async listCases() {
    return this.client.get('/cases/?page_size=50');
  }
  async getCase(id: number) {
    return this.client.get(`/cases/${id}/`);
  }
  async createCase(data: any) {
    return this.client.post('/cases/', data);
  }
  async caseTimeline(id: number) {
    return this.client.get(`/cases/${id}/timeline/`);
  }
  async caseStats() {
    return this.client.get('/cases/stats');
  }

  // ----- Documents -----
  async listDocuments() {
    return this.client.get('/documents/');
  }
  async uploadDocument(formData: FormData) {
    return this.client.post('/documents/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  }
  async listDocumentTypes() {
    return this.client.get('/documents/types/');
  }

  // ----- Payments -----
  async listPayments() {
    return this.client.get('/payments/');
  }
  async initiatePayment(payload: { invoice_id?: number; case_id?: number; amount?: number }) {
    return this.client.post('/payments/initiate/', payload);
  }

  // ----- Notifications -----
  async listNotifications() {
    return this.client.get('/notifications/');
  }

  // ----- Support -----
  async requestCallback(payload: { customer_name: string; phone: string; preferred_time: string; topic?: string }) {
    return this.client.post('/support/callbacks/', payload);
  }

  // ----- AI Assistant (mobile can use for complaint structuring) -----
  async structureComplaint(text: string, voiceTranscript?: string) {
    return this.client.post('/ai/complaint/structure', { text, voice_transcript: voiceTranscript });
  }

  // ----- Chat -----
  async listChatThreads() {
    return this.client.get('/chat/threads/');
  }
  async sendChatMessage(threadId: number, body: string) {
    return this.client.post(`/chat/threads/${threadId}/send/`, { body });
  }
  async getChatMessages(threadId: number, afterId: number = 0) {
    return this.client.get(`/chat/threads/${threadId}/messages/?after=${afterId}`);
  }

  // ----- Agreements -----
  async listAgreements() {
    return this.client.get('/agreements/');
  }
  async signAgreement(agreementId: number) {
    return this.client.post(`/agreements/${agreementId}/sign/`, { method: 'otp' });
  }

  // ----- Feedback -----
  async submitFeedback(data: any) {
    return this.client.post('/customers/feedback/', data);
  }

  // ----- Recovery -----
  async listRecoveries() {
    return this.client.get('/recovery/transactions/');
  }

  // ----- Invoices -----
  async listInvoices() {
    return this.client.get('/billing/invoices/');
  }

  // ----- iCal feed URL -----
  async getIcalUrl() {
    return this.client.get('/appointments/ical/me/');
  }
}

export const api = new ClaimBridgeAPI();
export default api;
