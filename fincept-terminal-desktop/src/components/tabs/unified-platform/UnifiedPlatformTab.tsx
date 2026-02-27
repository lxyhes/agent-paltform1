// Unified Platform Tab - 集成所有三个项目
import React, { useState } from 'react';
import { TabHeader } from '@/components/common/TabHeader';
import { TabFooter } from '@/components/common/TabFooter';
import { BarChart3, TrendingUp, ExternalLink, RefreshCw, ChevronDown, ChevronUp } from 'lucide-react';

const FINCEPT = {
  ORANGE: '#FF8800',
  WHITE: '#FFFFFF',
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
  HEADER_BG: '#1A1A1A',
  BORDER: '#2A2A2A',
  CYAN: '#00E5FF',
  GREEN: '#00D66F',
  GRAY: '#787878',
};

interface Platform {
  id: string;
  name: string;
  subtitle: string;
  description: string;
  icon: React.ElementType;
  color: string;
  url: string;
  port: number;
}

const platforms: Platform[] = [
  {
    id: 'factorhub',
    name: 'A股因子分析',
    subtitle: 'FactorHub',
    description: '量化因子分析、回测、挖掘',
    icon: BarChart3,
    color: FINCEPT.CYAN,
    url: 'http://localhost:8501',
    port: 8501,
  },
  {
    id: 'future-agent',
    name: '期货AI交易',
    subtitle: 'FutureAgent',
    description: '多Agent智能决策系统',
    icon: TrendingUp,
    color: FINCEPT.GREEN,
    url: 'http://localhost:8502',
    port: 8502,
  },
];

const UnifiedPlatformTab: React.FC = () => {
  const [activePlatform, setActivePlatform] = useState<string>('factorhub');
  const [iframeKey, setIframeKey] = useState<number>(0);
  const [showToolbar, setShowToolbar] = useState<boolean>(true);

  const handleRefresh = () => {
    setIframeKey(prev => prev + 1);
  };

  const handleOpenInNewTab = (url: string) => {
    window.open(url, '_blank');
  };

  const toggleToolbar = () => {
    setShowToolbar(!showToolbar);
  };

  const currentPlatform = platforms.find(p => p.id === activePlatform);

  return (
    <div style={{
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: FINCEPT.DARK_BG,
    }}>
      <TabHeader
        title="量化金融综合平台"
        subtitle="QuantPlatform - 三合一金融分析系统"
      />

      {/* 紧凑的工具栏 */}
      {showToolbar && (
        <div style={{
          padding: '6px 12px',
          backgroundColor: FINCEPT.HEADER_BG,
          borderBottom: `1px solid ${FINCEPT.BORDER}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}>
          <div style={{
            display: 'flex',
            gap: '8px',
          }}>
            {platforms.map((platform) => {
              const Icon = platform.icon;
              const isActive = activePlatform === platform.id;
              return (
                <button
                  key={platform.id}
                  onClick={() => setActivePlatform(platform.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '5px 10px',
                    backgroundColor: isActive ? platform.color : 'transparent',
                    color: isActive ? FINCEPT.DARK_BG : FINCEPT.WHITE,
                    border: `1px solid ${isActive ? platform.color : FINCEPT.BORDER}`,
                    borderRadius: '3px',
                    cursor: 'pointer',
                    fontSize: '11px',
                    fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                    fontWeight: isActive ? 600 : 400,
                    transition: 'all 0.2s ease',
                  }}
                  onMouseEnter={(e) => {
                    if (!isActive) {
                      e.currentTarget.style.borderColor = platform.color;
                      e.currentTarget.style.backgroundColor = `${platform.color}15`;
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!isActive) {
                      e.currentTarget.style.borderColor = FINCEPT.BORDER;
                      e.currentTarget.style.backgroundColor = 'transparent';
                    }
                  }}
                >
                  <Icon size={12} />
                  <span>{platform.name}</span>
                </button>
              );
            })}
          </div>

          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}>
            {currentPlatform && (
              <>
                <span style={{
                  fontSize: '10px',
                  color: FINCEPT.GRAY,
                  fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                }}>
                  {currentPlatform.subtitle}
                </span>
                <div style={{
                  width: '1px',
                  height: '16px',
                  backgroundColor: FINCEPT.BORDER,
                }} />
                <button
                  onClick={handleRefresh}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '4px 8px',
                    backgroundColor: 'transparent',
                    color: FINCEPT.GRAY,
                    border: 'none',
                    borderRadius: '3px',
                    cursor: 'pointer',
                    fontSize: '10px',
                    fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.color = FINCEPT.WHITE;
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.color = FINCEPT.GRAY;
                  }}
                >
                  <RefreshCw size={12} />
                </button>
                <button
                  onClick={() => handleOpenInNewTab(currentPlatform.url)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '4px 8px',
                    backgroundColor: 'transparent',
                    color: FINCEPT.CYAN,
                    border: 'none',
                    borderRadius: '3px',
                    cursor: 'pointer',
                    fontSize: '10px',
                    fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundColor = `${FINCEPT.CYAN}15`;
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundColor = 'transparent';
                  }}
                >
                  <ExternalLink size={12} />
                </button>
              </>
            )}
          </div>
        </div>
      )}

      {/* 折叠按钮 */}
      <div
        onClick={toggleToolbar}
        style={{
          height: '6px',
          backgroundColor: FINCEPT.HEADER_BG,
          borderBottom: `1px solid ${FINCEPT.BORDER}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'pointer',
          transition: 'all 0.2s ease',
        }}
        onMouseEnter={(e) => {
          e.currentTarget.style.backgroundColor = FINCEPT.PANEL_BG;
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.backgroundColor = FINCEPT.HEADER_BG;
        }}
      >
        <div style={{
          width: '30px',
          height: '2px',
          backgroundColor: FINCEPT.GRAY,
          borderRadius: '1px',
        }} />
      </div>

      {/* iframe 容器 - 最大化空间 */}
      <div style={{
        flex: 1,
        overflow: 'hidden',
        backgroundColor: FINCEPT.PANEL_BG,
        position: 'relative',
      }}>
        {currentPlatform && (
          <iframe
            key={`${activePlatform}-${iframeKey}`}
            src={currentPlatform.url}
            style={{
              width: '100%',
              height: '100%',
              border: 'none',
              backgroundColor: FINCEPT.DARK_BG,
            }}
            title={currentPlatform.name}
            allow="clipboard-read; clipboard-write"
          />
        )}
      </div>

      <TabFooter tabName="UnifiedPlatform" />
    </div>
  );
};

export default UnifiedPlatformTab;
