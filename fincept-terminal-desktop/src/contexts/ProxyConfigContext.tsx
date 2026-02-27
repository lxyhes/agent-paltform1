/**
 * Proxy Configuration Context
 * Allows users to manually configure HTTP/HTTPS proxy settings
 */

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { saveSetting, getSetting } from '@/services/core/sqliteService';

interface ProxyConfig {
  enabled: boolean;
  httpProxy?: string;
  httpsProxy?: string;
  noProxy?: string; // Comma-separated list of hosts to bypass proxy
}

interface ProxyConfigContextType {
  config: ProxyConfig;
  setConfig: (config: ProxyConfig) => Promise<void>;
  testConnection: (url?: string) => Promise<{ success: boolean; message: string }>;
}

const ProxyConfigContext = createContext<ProxyConfigContextType | null>(null);

export function ProxyConfigProvider({ children }: { children: React.ReactNode }) {
  const [config, setConfigState] = useState<ProxyConfig>({
    enabled: false,
  });

  console.log('[ProxyConfigProvider] Rendering with config:', config);

  // Load saved config on mount
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const saved = await getSetting('proxy_config');
        if (saved) {
          const parsed = JSON.parse(saved) as ProxyConfig;
          setConfigState(parsed);
          console.log('[ProxyConfigProvider] Loaded saved config:', parsed);
        }
      } catch (error) {
        console.error('[ProxyConfig] Failed to load config:', error);
      }
    };
    loadConfig();
  }, []);

  const setConfig = useCallback(async (newConfig: ProxyConfig) => {
    setConfigState(newConfig);
    try {
      await saveSetting('proxy_config', JSON.stringify(newConfig), 'proxy');
      console.log('[ProxyConfig] Config saved:', newConfig);
    } catch (error) {
      console.error('[ProxyConfig] Failed to save config:', error);
    }
  }, []);

  const testConnection = useCallback(async (url = 'https://api.kraken.com/0/public/Time') => {
    try {
      // 如果启用了代理，传入代理配置
      const customProxy = config.enabled ? (config.httpsProxy || config.httpProxy) : undefined;
      console.log('[ProxyConfig] Testing connection with proxy:', customProxy);

      const result = await invoke<boolean>('test_network_connection', {
        url,
        customProxy,
      });
      return {
        success: result,
        message: result ? '连接成功' : '连接失败（超时或网络错误）',
      };
    } catch (error) {
      return {
        success: false,
        message: `测试失败: ${error}`,
      };
    }
  }, [config.enabled, config.httpsProxy, config.httpProxy]);

  const contextValue = { config, setConfig, testConnection };
  console.log('[ProxyConfigProvider] Providing context value:', contextValue);

  return (
    <ProxyConfigContext.Provider value={contextValue}>
      {children}
    </ProxyConfigContext.Provider>
  );
}

export function useProxyConfig() {
  const context = useContext(ProxyConfigContext);
  console.log('[useProxyConfig] Context value:', context);
  if (!context) {
    console.error('[useProxyConfig] Context is null!');
    throw new Error('useProxyConfig must be used within ProxyConfigProvider');
  }
  return context;
}