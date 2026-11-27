/**
 * Auth context — manages authentication state across the app.
 */
import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import api from '../api/client';

interface User {
  id: number;
  phone: string;
  first_name: string;
  last_name: string;
  role: string;
  phone_verified: boolean;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  requiresOnboarding: boolean;
  pendingPhone: string | null;
  login: (phone: string) => Promise<void>;
  verifyOtp: (phone: string, code: string) => Promise<{ requiresOnboarding?: boolean; requiresMfa?: boolean }>;
  completeOnboarding: (data: { phone: string; first_name: string; last_name?: string; email?: string }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [requiresOnboarding, setRequiresOnboarding] = useState(false);
  const [pendingPhone, setPendingPhone] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      const hasToken = await api.hasToken();
      if (hasToken) {
        try {
          const r = await api.me();
          setUser(r.data);
        } catch {
          await api.clearTokens();
        }
      }
      setLoading(false);
    })();
  }, []);

  const login = async (phone: string) => {
    await api.requestOtp(phone);
    setPendingPhone(phone);
  };

  const verifyOtp = async (phone: string, code: string) => {
    const r = await api.verifyOtp(phone, code);
    if (r.data.requires_onboarding) {
      setRequiresOnboarding(true);
      return { requiresOnboarding: true };
    }
    if (r.data.requires_mfa) {
      return { requiresMfa: true };
    }
    if (r.data.access) {
      await api.setTokens(r.data.access, r.data.refresh);
      const meResp = await api.me();
      setUser(meResp.data);
      setRequiresOnboarding(false);
    }
    return {};
  };

  const completeOnboarding = async (data: { phone: string; first_name: string; last_name?: string; email?: string }) => {
    const r = await api.onboard(data);
    if (r.data.access) {
      await api.setTokens(r.data.access, r.data.refresh);
      const meResp = await api.me();
      setUser(meResp.data);
      setRequiresOnboarding(false);
    }
  };

  const logout = async () => {
    try {
      const refresh = await (await import('expo-secure-store')).getItemAsync('cb_refresh');
      if (refresh) await api.logout(refresh);
    } catch {}
    await api.clearTokens();
    setUser(null);
    setRequiresOnboarding(false);
    setPendingPhone(null);
  };

  const refreshUser = async () => {
    try {
      const r = await api.me();
      setUser(r.data);
    } catch {}
  };

  return (
    <AuthContext.Provider value={{
      user, loading, isAuthenticated: !!user, requiresOnboarding, pendingPhone,
      login, verifyOtp, completeOnboarding, logout, refreshUser,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
