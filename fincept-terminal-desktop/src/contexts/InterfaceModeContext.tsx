// File: src/contexts/InterfaceModeContext.tsx
// Context for managing interface mode switching between Terminal and Chat modes

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { saveSetting, getSetting } from '@/services/core/sqliteService';

const STORAGE_KEY = 'interface_mode';

export type InterfaceMode = 'terminal' | 'chat';

interface InterfaceModeContextType {
  mode: InterfaceMode;
  setMode: (mode: InterfaceMode) => void;
  toggleMode: () => void;
}

const InterfaceModeContext = createContext<InterfaceModeContextType | undefined>(undefined);

export const useInterfaceMode = () => {
  const context = useContext(InterfaceModeContext);
  if (!context) {
    throw new Error('useInterfaceMode must be used within InterfaceModeProvider');
  }
  return context;
};

interface InterfaceModeProviderProps {
  children: ReactNode;
}

export const InterfaceModeProvider: React.FC<InterfaceModeProviderProps> = ({ children }) => {
  const [mode, setMode] = useState<InterfaceMode>('terminal');

  // Load saved mode from storage on mount
  useEffect(() => {
    const loadMode = async () => {
      try {
        const savedMode = await getSetting(STORAGE_KEY);
        if (savedMode === 'terminal' || savedMode === 'chat') {
          setMode(savedMode);
        }
      } catch (error) {
        console.error('[InterfaceModeContext] Failed to load mode from storage:', error);
      }
    };
    loadMode();
  }, []);

  // Save mode to storage when it changes
  useEffect(() => {
    const saveMode = async () => {
      try {
        await saveSetting(STORAGE_KEY, mode, 'ui');
      } catch (error) {
        console.error('[InterfaceModeContext] Failed to save mode to storage:', error);
      }
    };
    saveMode();
  }, [mode]);

  const toggleMode = () => {
    setMode(prev => prev === 'terminal' ? 'chat' : 'terminal');
  };

  return (
    <InterfaceModeContext.Provider value={{ mode, setMode, toggleMode }}>
      {children}
    </InterfaceModeContext.Provider>
  );
};
