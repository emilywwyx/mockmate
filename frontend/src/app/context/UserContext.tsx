import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api } from '../lib/api';
import type { SettingsResponse } from '../lib/types';

interface UserContextType extends SettingsResponse {
  saveSettings: (next: SettingsResponse) => Promise<void>;
  refreshSettings: () => Promise<void>;
}

const UserContext = createContext<UserContextType | undefined>(undefined);

const fallback: SettingsResponse = {
  userName: 'User Name',
  userEmail: 'user@email.com',
  defaultDuration: 45,
  defaultDifficulty: 'Medium',
  hintsEnabled: true,
};

export function UserProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<SettingsResponse>(fallback);

  const refreshSettings = async () => {
    try {
      const data = await api.getSettings();
      setSettings(data);
    } catch {
      // keep fallback
    }
  };

  useEffect(() => {
    refreshSettings();
  }, []);

  const saveSettings = async (next: SettingsResponse) => {
    const saved = await api.updateSettings(next);
    setSettings(saved);
  };

  const value = useMemo(
    () => ({ ...settings, saveSettings, refreshSettings }),
    [settings],
  );

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>;
}

export function useUser() {
  const context = useContext(UserContext);
  if (!context) throw new Error('useUser must be used within a UserProvider');
  return context;
}
