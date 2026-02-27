import React, { useState, useEffect } from 'react';
import { useProxyConfig } from '@/contexts/ProxyConfigContext';
import { Globe, Shield, Check, X, RefreshCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export const ProxyConfigPanel: React.FC = () => {
  const { t } = useTranslation('settings');
  const { config, setConfig, testConnection } = useProxyConfig();
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  const [httpProxy, setHttpProxy] = useState('');
  const [httpsProxy, setHttpsProxy] = useState('');
  const [noProxy, setNoProxy] = useState('');

  // 当 config 加载完成后，更新本地状态
  useEffect(() => {
    setHttpProxy(config.httpProxy || '');
    setHttpsProxy(config.httpsProxy || '');
    setNoProxy(config.noProxy || '');
  }, [config.httpProxy, config.httpsProxy, config.noProxy]);

  const handleSave = async () => {
    await setConfig({
      enabled: true,
      httpProxy: httpProxy || undefined,
      httpsProxy: httpsProxy || undefined,
      noProxy: noProxy || undefined,
    });
    setTestResult(null);
    alert(t('proxy.saveSuccess'));
  };

  const handleDisable = async () => {
    await setConfig({
      enabled: false,
    });
    setTestResult(null);
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    const result = await testConnection();
    setTestResult(result);
    setTesting(false);
  };

  return (
    <div style={{
      padding: '20px',
      background: '#0a0a0a',
      border: '1px solid #2a2a2a',
      borderRadius: '6px',
    }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
        marginBottom: '20px',
        paddingBottom: '15px',
        borderBottom: '1px solid #2a2a2a',
      }}>
        <Globe size={20} color="#888" />
        <h3 style={{
          color: '#fff',
          fontSize: '14px',
          fontWeight: 600,
          margin: 0,
        }}>
          {t('proxy.title')}
        </h3>
        {config.enabled && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            padding: '4px 8px',
            background: '#1a1a1a',
            borderRadius: '3px',
            fontSize: '11px',
            color: '#4ade80',
          }}>
            <Shield size={12} />
            {t('proxy.enabled')}
          </div>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <label style={{
          display: 'block',
          color: '#888',
          fontSize: '11px',
          marginBottom: '8px',
          fontWeight: 500,
        }}>
          {t('proxy.httpProxy')}
        </label>
        <input
          type="text"
          value={httpProxy}
          onChange={(e) => setHttpProxy(e.target.value)}
          placeholder="http://127.0.0.1:7890"
          disabled={!config.enabled}
          style={{
            width: '100%',
            padding: '10px 12px',
            background: '#1a1a1a',
            border: '1px solid #2a2a2a',
            borderRadius: '4px',
            color: '#fff',
            fontSize: '12px',
            outline: 'none',
            transition: 'border-color 0.2s',
          }}
          onFocus={(e) => {
            if (config.enabled) {
              e.target.style.borderColor = '#3b82f6';
            }
          }}
          onBlur={(e) => {
            e.target.style.borderColor = '#2a2a2a';
          }}
        />
        <div style={{
          marginTop: '6px',
          fontSize: '10px',
          color: '#666',
        }}>
          Example: http://127.0.0.1:7890
        </div>
      </div>

      <div style={{ marginBottom: '20px' }}>
        <label style={{
          display: 'block',
          color: '#888',
          fontSize: '11px',
          marginBottom: '8px',
          fontWeight: 500,
        }}>
          {t('proxy.httpsProxy')}
        </label>
        <input
          type="text"
          value={httpsProxy}
          onChange={(e) => setHttpsProxy(e.target.value)}
          placeholder="http://127.0.0.1:7890"
          disabled={!config.enabled}
          style={{
            width: '100%',
            padding: '10px 12px',
            background: '#1a1a1a',
            border: '1px solid #2a2a2a',
            borderRadius: '4px',
            color: '#fff',
            fontSize: '12px',
            outline: 'none',
            transition: 'border-color 0.2s',
          }}
          onFocus={(e) => {
            if (config.enabled) {
              e.target.style.borderColor = '#3b82f6';
            }
          }}
          onBlur={(e) => {
            e.target.style.borderColor = '#2a2a2a';
          }}
        />
        <div style={{
          marginTop: '6px',
          fontSize: '10px',
          color: '#666',
        }}>
          Example: http://127.0.0.1:7890 (recommended for HTTPS connections)
        </div>
      </div>

      <div style={{ marginBottom: '20px' }}>
        <label style={{
          display: 'block',
          color: '#888',
          fontSize: '11px',
          marginBottom: '8px',
          fontWeight: 500,
        }}>
          {t('proxy.noProxy')}
        </label>
        <input
          type="text"
          value={noProxy}
          onChange={(e) => setNoProxy(e.target.value)}
          placeholder="localhost,127.0.0.1,192.168.*"
          disabled={!config.enabled}
          style={{
            width: '100%',
            padding: '10px 12px',
            background: '#1a1a1a',
            border: '1px solid #2a2a2a',
            borderRadius: '4px',
            color: '#fff',
            fontSize: '12px',
            outline: 'none',
            transition: 'border-color 0.2s',
          }}
          onFocus={(e) => {
            if (config.enabled) {
              e.target.style.borderColor = '#3b82f6';
            }
          }}
          onBlur={(e) => {
            e.target.style.borderColor = '#2a2a2a';
          }}
        />
        <div style={{
          marginTop: '6px',
          fontSize: '10px',
          color: '#666',
        }}>
          Comma-separated list of hosts to bypass proxy
        </div>
      </div>

      <div style={{
        display: 'flex',
        gap: '10px',
        marginBottom: '15px',
      }}>
        {config.enabled ? (
          <>
            <button
              onClick={handleSave}
              disabled={testing}
              style={{
                flex: 1,
                padding: '10px 16px',
                background: '#3b82f6',
                color: '#fff',
                border: 'none',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: 500,
                cursor: testing ? 'not-allowed' : 'pointer',
                opacity: testing ? 0.6 : 1,
                transition: 'all 0.2s',
              }}
              onMouseEnter={(e) => {
                if (!testing) {
                  e.target.style.background = '#2563eb';
                }
              }}
              onMouseLeave={(e) => {
                e.target.style.background = '#3b82f6';
              }}
            >
              {t('proxy.save')}
            </button>
            <button
              onClick={handleDisable}
              disabled={testing}
              style={{
                flex: 1,
                padding: '10px 16px',
                background: '#ef4444',
                color: '#fff',
                border: 'none',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: 500,
                cursor: testing ? 'not-allowed' : 'pointer',
                opacity: testing ? 0.6 : 1,
                transition: 'all 0.2s',
              }}
              onMouseEnter={(e) => {
                if (!testing) {
                  e.target.style.background = '#dc2626';
                }
              }}
              onMouseLeave={(e) => {
                e.target.style.background = '#ef4444';
              }}
            >
              {t('proxy.disabled')}
            </button>
          </>
        ) : (
          <button
            onClick={() => {
              setConfig({ enabled: true });
              setTestResult(null);
            }}
            style={{
              flex: 1,
              padding: '10px 16px',
              background: '#22c55e',
              color: '#fff',
              border: 'none',
              borderRadius: '4px',
              fontSize: '12px',
              fontWeight: 500,
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
            onMouseEnter={(e) => {
              e.target.style.background = '#16a34a';
            }}
            onMouseLeave={(e) => {
              e.target.style.background = '#22c55e';
            }}
          >
            {t('proxy.enabled')}
          </button>
        )}
      </div>

      {config.enabled && (
        <div style={{
          padding: '15px',
          background: '#1a1a1a',
          border: '1px solid #2a2a2a',
          borderRadius: '4px',
        }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            marginBottom: '10px',
          }}>
            <span style={{
              color: '#888',
              fontSize: '11px',
              fontWeight: 500,
            }}>
              {t('proxy.test')}
            </span>
            <button
              onClick={handleTest}
              disabled={testing}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 12px',
                background: '#3b82f6',
                color: '#fff',
                border: 'none',
                borderRadius: '3px',
                fontSize: '11px',
                fontWeight: 500,
                cursor: testing ? 'not-allowed' : 'pointer',
                opacity: testing ? 0.6 : 1,
                transition: 'all 0.2s',
              }}
              onMouseEnter={(e) => {
                if (!testing) {
                  e.target.style.background = '#2563eb';
                }
              }}
              onMouseLeave={(e) => {
                e.target.style.background = '#3b82f6';
              }}
            >
              {testing ? (
                <>
                  <RefreshCw size={12} style={{ animation: 'spin 1s linear infinite' }} />
                  {t('proxy.testing')}
                </>
              ) : (
                <>
                  <RefreshCw size={12} />
                  {t('proxy.test')}
                </>
              )}
            </button>
          </div>

          {testResult && (
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px',
              background: testResult.success ? 'rgba(74, 222, 128, 0.1)' : 'rgba(239, 68, 68, 0.1)',
              border: `1px solid ${testResult.success ? '#4ade80' : '#ef4444'}`,
              borderRadius: '3px',
            }}>
              {testResult.success ? (
                <Check size={16} color="#4ade80" />
              ) : (
                <X size={16} color="#ef4444" />
              )}
              <span style={{
                fontSize: '11px',
                color: testResult.success ? '#4ade80' : '#ef4444',
              }}>
                {testResult.message}
              </span>
            </div>
          )}
        </div>
      )}

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
};