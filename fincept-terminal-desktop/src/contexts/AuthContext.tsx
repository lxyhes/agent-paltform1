// File: src/contexts/AuthContext.tsx
// Authentication context using local Tauri backend - no external server required

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { LocalAuthApiService } from '@/services/auth/localAuthApi';
import { saveSetting, getSetting } from '@/services/core/sqliteService';

// Types
export interface SessionData {
  authenticated: boolean;
  user_type: 'guest' | 'registered' | null;
  api_key: string | null;
  device_id: string;
  user_info?: {
    username?: string;
    email?: string;
    account_type?: string;
    credit_balance?: number;
    is_verified?: boolean;
    mfa_enabled?: boolean;
  };
  // Compatibility properties
  expires_at?: string;
  daily_limit?: number;
  requests_today?: number;
  subscription?: any;
}

interface AuthContextType {
  session: SessionData | null;
  isLoading: boolean;
  isFirstTimeUser: boolean;
  login: (email: string, password: string) => Promise<{ success: boolean; error?: string }>;
  signup: (
    username: string,
    email: string,
    password: string,
    phone?: string,
    country?: string,
    country_code?: string
  ) => Promise<{ success: boolean; error?: string }>;
  logout: () => Promise<void>;
  setupGuestAccess: () => Promise<{ success: boolean; error?: string }>;
  // Compatibility properties (no longer used but kept for type compatibility)
  availablePlans: any[];
  isLoadingPlans: boolean;
  fetchPlans: () => Promise<any>;
  createPaymentSession: (planId: string, currency?: string) => Promise<any>;
  refreshUserData: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Device ID generation
const generateDeviceId = (): string => {
  const info = {
    platform: navigator.platform,
    userAgent: navigator.userAgent,
    language: navigator.language,
    screenRes: `${window.screen.width}x${window.screen.height}`,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
  };
  
  const infoString = JSON.stringify(info);
  let hash = 0;
  for (let i = 0; i < infoString.length; i++) {
    const char = infoString.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash;
  }
  
  const hashStr = Math.abs(hash).toString(16);
  const timestamp = Date.now().toString(36);
  const random = Math.random().toString(36).substring(2);
  
  return `fincept_desktop_${hashStr}_${timestamp}_${random}`.substring(0, 255);
};

// Session storage
const STORAGE_KEY = 'fincept_session';

const saveSession = async (session: SessionData) => {
  try {
    await saveSetting(STORAGE_KEY, JSON.stringify(session), 'auth');
  } catch (error) {
    console.error('Failed to save session:', error);
  }
};

const loadSession = async (): Promise<SessionData | null> => {
  try {
    const stored = await getSetting(STORAGE_KEY);
    if (!stored) return null;
    return JSON.parse(stored);
  } catch (error) {
    console.error('Failed to load session:', error);
    return null;
  }
};

const clearSession = async () => {
  try {
    await saveSetting(STORAGE_KEY, '', 'auth');
  } catch (error) {
    console.error('Failed to clear session:', error);
  }
};

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [session, setSession] = useState<SessionData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isFirstTimeUser, setIsFirstTimeUser] = useState(false);

  // Initialize session on app load
  useEffect(() => {
    const initializeSession = async () => {
      try {
        const stored = await getSetting(STORAGE_KEY);
        setIsFirstTimeUser(!stored);
        
        const savedSession = await loadSession();
        if (savedSession?.api_key) {
          // Validate session with local backend
          const isValid = await LocalAuthApiService.checkAuthStatus(savedSession.api_key);
          if (isValid) {
            const userProfile = await LocalAuthApiService.getUserProfile(savedSession.api_key);
            if (userProfile) {
              setSession({
                ...savedSession,
                authenticated: true,
                user_info: {
                  username: userProfile.username,
                  email: userProfile.email,
                  account_type: userProfile.account_type,
                  credit_balance: userProfile.credit_balance,
                  is_verified: true,
                  mfa_enabled: false
                }
              });
            }
          } else {
            await clearSession();
          }
        }
      } catch (error) {
        console.error('Session initialization error:', error);
      } finally {
        setIsLoading(false);
      }
    };

    initializeSession();
  }, []);

  // Login function
  const login = async (email: string, password: string): Promise<{ success: boolean; error?: string }> => {
    try {
      const result = await LocalAuthApiService.login({ email, password });

      if (result.success && result.api_key) {
        const newSession: SessionData = {
          authenticated: true,
          user_type: 'registered',
          api_key: result.api_key,
          device_id: generateDeviceId(),
          user_info: result.user ? {
            username: result.user.username,
            email: result.user.email,
            account_type: result.user.account_type,
            credit_balance: result.user.credit_balance,
            is_verified: true,
            mfa_enabled: false
          } : {
            email,
            account_type: 'free',
            credit_balance: 0
          }
        };

        setSession(newSession);
        await saveSession(newSession);
        setIsFirstTimeUser(false);

        return { success: true };
      } else {
        return { success: false, error: result.error || 'Login failed' };
      }
    } catch (error) {
      return { success: false, error: error instanceof Error ? error.message : 'Login failed' };
    }
  };

  // Signup function
  const signup = async (
    username: string,
    email: string,
    password: string,
    phone?: string,
    country?: string,
    country_code?: string
  ): Promise<{ success: boolean; error?: string }> => {
    try {
      // Try to login first (if user exists)
      const loginResult = await LocalAuthApiService.login({ email, password });
      if (loginResult.success && loginResult.api_key) {
        const newSession: SessionData = {
          authenticated: true,
          user_type: 'registered',
          api_key: loginResult.api_key,
          device_id: generateDeviceId(),
          user_info: loginResult.user ? {
            username: loginResult.user.username,
            email: loginResult.user.email,
            account_type: loginResult.user.account_type,
            credit_balance: loginResult.user.credit_balance,
            is_verified: true,
            mfa_enabled: false
          } : {
            email,
            account_type: 'free',
            credit_balance: 0
          }
        };

        setSession(newSession);
        await saveSession(newSession);
        setIsFirstTimeUser(false);
        return { success: true };
      }

      // Register new user
      const result = await LocalAuthApiService.register({
        username,
        email,
        password,
        phone: phone || null,
        country: country || null,
        country_code: country_code || null
      });

      if (result.success && result.api_key) {
        const newSession: SessionData = {
          authenticated: true,
          user_type: 'registered',
          api_key: result.api_key,
          device_id: generateDeviceId(),
          user_info: result.user ? {
            username: result.user.username,
            email: result.user.email,
            account_type: result.user.account_type,
            credit_balance: result.user.credit_balance,
            is_verified: true,
            mfa_enabled: false
          } : {
            username,
            email,
            account_type: 'free',
            credit_balance: 0
          }
        };

        setSession(newSession);
        await saveSession(newSession);
        setIsFirstTimeUser(false);
        return { success: true };
      } else {
        return { success: false, error: result.error || 'Registration failed' };
      }
    } catch (error) {
      return { success: false, error: error instanceof Error ? error.message : 'Registration failed' };
    }
  };

  // Logout function
  const logout = async (): Promise<void> => {
    setSession(null);
    await clearSession();
  };

  // Guest access setup
  const setupGuestAccess = async (): Promise<{ success: boolean; error?: string }> => {
    try {
      const guestSession: SessionData = {
        authenticated: true,
        user_type: 'guest',
        api_key: 'guest_' + Date.now(),
        device_id: generateDeviceId(),
        user_info: {
          username: 'Guest User',
          email: '',
          account_type: 'guest',
          credit_balance: 0,
          is_verified: false,
          mfa_enabled: false
        }
      };

      setSession(guestSession);
      await saveSession(guestSession);
      setIsFirstTimeUser(false);

      return { success: true };
    } catch (error) {
      return { success: false, error: error instanceof Error ? error.message : 'Guest setup failed' };
    }
  };

  // Compatibility functions (no-op)
  const availablePlans: any[] = [];
  const isLoadingPlans = false;
  const fetchPlans = async () => ({ success: true });
  const createPaymentSession = async () => ({ success: false, error: 'Not implemented' });
  const refreshUserData = async () => {};

  const value: AuthContextType = {
    session,
    isLoading,
    isFirstTimeUser,
    login,
    signup,
    logout,
    setupGuestAccess,
    availablePlans,
    isLoadingPlans,
    fetchPlans,
    createPaymentSession,
    refreshUserData
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
