// QuantPlatform Widget - 集成 FactorHub 和 FutureAgent 入口
import React from 'react';
import { BarChart3, TrendingUp, ExternalLink } from 'lucide-react';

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

interface QuantPlatformWidgetProps {
  onNavigate?: (tab: string) => void;
}

const QuantPlatformWidget: React.FC<QuantPlatformWidgetProps> = ({ onNavigate }) => {
  const platforms = [
    {
      id: 'factorhub',
      name: 'A股因子分析',
      subtitle: 'FactorHub',
      description: '量化因子分析、回测、挖掘',
      icon: BarChart3,
      color: FINCEPT.ORANGE,
      port: 8501,
      url: 'http://localhost:8501',
    },
    {
      id: 'future-agent',
      name: '期货AI交易',
      subtitle: 'FutureAgent',
      description: '多Agent智能决策系统',
      icon: TrendingUp,
      color: FINCEPT.GREEN,
      port: 8502,
      url: 'http://localhost:8502',
    },
  ];

  const handleClick = (platform: typeof platforms[0]) => {
    if (onNavigate) {
      onNavigate(platform.id);
    } else {
      window.open(platform.url, '_blank');
    }
  };

  return (
    <div style={{
      height: '100%',
      backgroundColor: FINCEPT.DARK_BG,
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* Header */}
      <div style={{
        padding: '12px 16px',
        backgroundColor: FINCEPT.HEADER_BG,
        borderBottom: `1px solid ${FINCEPT.BORDER}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{
          fontSize: '11px',
          fontWeight: 600,
          color: FINCEPT.WHITE,
          fontFamily: '"IBM Plex Mono", "Consolas", monospace',
          letterSpacing: '0.5px',
        }}>
          QUANT PLATFORM
        </div>
        <div style={{
          fontSize: '9px',
          color: FINCEPT.GRAY,
          fontFamily: '"IBM Plex Mono", "Consolas", monospace',
        }}>
          量化分析中心
        </div>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        padding: '16px',
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        overflow: 'auto',
      }}>
        {platforms.map((platform) => {
          const Icon = platform.icon;
          return (
            <div
              key={platform.id}
              onClick={() => handleClick(platform)}
              style={{
                backgroundColor: FINCEPT.PANEL_BG,
                border: `1px solid ${FINCEPT.BORDER}`,
                borderRadius: '4px',
                padding: '16px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                alignItems: 'center',
                gap: '16px',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = platform.color;
                e.currentTarget.style.backgroundColor = `${platform.color}10`;
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = FINCEPT.BORDER;
                e.currentTarget.style.backgroundColor = FINCEPT.PANEL_BG;
              }}
            >
              {/* Icon */}
              <div style={{
                width: '48px',
                height: '48px',
                borderRadius: '8px',
                backgroundColor: `${platform.color}20`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
              }}>
                <Icon size={24} style={{ color: platform.color }} />
              </div>

              {/* Info */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{
                  fontSize: '13px',
                  fontWeight: 600,
                  color: FINCEPT.WHITE,
                  fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                  marginBottom: '4px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}>
                  {platform.name}
                  <span style={{
                    fontSize: '9px',
                    color: platform.color,
                    backgroundColor: `${platform.color}20`,
                    padding: '2px 6px',
                    borderRadius: '2px',
                  }}>
                    {platform.subtitle}
                  </span>
                </div>
                <div style={{
                  fontSize: '10px',
                  color: FINCEPT.GRAY,
                  fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                  marginBottom: '4px',
                }}>
                  {platform.description}
                </div>
                <div style={{
                  fontSize: '9px',
                  color: FINCEPT.CYAN,
                  fontFamily: '"IBM Plex Mono", "Consolas", monospace',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                }}>
                  <ExternalLink size={10} />
                  localhost:{platform.port}
                </div>
              </div>

              {/* Arrow */}
              <div style={{
                color: FINCEPT.GRAY,
                fontSize: '18px',
              }}>
                →
              </div>
            </div>
          );
        })}

        {/* Status Indicator */}
        <div style={{
          marginTop: 'auto',
          padding: '12px',
          backgroundColor: FINCEPT.HEADER_BG,
          borderRadius: '4px',
          border: `1px solid ${FINCEPT.BORDER}`,
        }}>
          <div style={{
            fontSize: '9px',
            color: FINCEPT.GRAY,
            fontFamily: '"IBM Plex Mono", "Consolas", monospace',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
            marginBottom: '8px',
          }}>
            服务状态
          </div>
          <div style={{
            display: 'flex',
            gap: '16px',
          }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '10px',
              color: FINCEPT.WHITE,
              fontFamily: '"IBM Plex Mono", "Consolas", monospace',
            }}>
              <span style={{
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                backgroundColor: FINCEPT.GREEN,
              }} />
              FactorHub :8501
            </div>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '10px',
              color: FINCEPT.WHITE,
              fontFamily: '"IBM Plex Mono", "Consolas", monospace',
            }}>
              <span style={{
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                backgroundColor: FINCEPT.GREEN,
              }} />
              FutureAgent :8502
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default QuantPlatformWidget;
