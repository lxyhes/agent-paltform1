import React from 'react';
import { X, RefreshCw, Settings } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export interface BaseWidgetProps {
  id: string;
  title: string;
  onRemove?: () => void;
  onRefresh?: () => void;
  onConfigure?: () => void;
  children: React.ReactNode;
  isLoading?: boolean;
  error?: string | null;
  headerColor?: string;
}

export const BaseWidget: React.FC<BaseWidgetProps> = ({
  title,
  onRemove,
  onRefresh,
  onConfigure,
  children,
  isLoading = false,
  error = null,
  headerColor
}) => {
  const { t } = useTranslation('dashboard');
  // 👇 终极版完美汉化拦截数组（严格按照从长到短排序，防止被提前截断） 👇
  const titleMap = [
    // 优先匹配最长、最特殊的组合标题（包含原代码的拼写错误）
    { key: "news - categroyregulatory", val: "实时资讯 - 监管动态" },
    { key: "news - categoryregulatory", val: "实时资讯 - 监管动态" },
    { key: "news - categorymarkets", val: "实时资讯 - 市场动态" },
    { key: "markets -tech", val: "市场数据 - 科技板块" },
    { key: "markets - tech", val: "市场数据 - 科技板块" },
    { key: "polymarket - top markets", val: "预测市场 - 热门事件" },
    { key: "geopolitical risk monitor", val: "地缘政治风险监控" },

    // 然后匹配标准的单个标题
    { key: "global indices", val: "全球指数" },
    { key: "forex", val: "外汇市场" },
    { key: "crypto", val: "加密货币" },
    { key: "commodities", val: "大宗商品" },
    { key: "news", val: "实时资讯" },
    { key: "forum", val: "社区动态" },
    { key: "watchlist", val: "自选列表" },
    { key: "maritime intelligence", val: "海事追踪" },
    { key: "data sources", val: "数据源" },
    { key: "polymarket", val: "预测市场" },
    { key: "economic indicators", val: "经济指标" },
    { key: "portfolio summary", val: "投资组合摘要" },
    { key: "price alerts", val: "价格预警" },
    { key: "economic calendar", val: "经济日历" },
    { key: "quick trade", val: "快捷交易" },
    { key: "geopolitics", val: "地缘政治" },
    { key: "trading performance", val: "交易表现" },
    { key: "world monitor", val: "全球情报雷达" },
    { key: "markets", val: "市场数据" }
  ];

  // 智能匹配逻辑
  let displayTitle = title;
  if (typeof title === 'string') {
      const lowerTitle = title.toLowerCase();
      for (const item of titleMap) {
          if (lowerTitle.includes(item.key)) {
              displayTitle = item.val;
              break; // 匹配到最长合适的中文后立刻跳出
          }
      }
  }
  return (
    <div style={{
      height: '100%',
      width: '100%',
      backgroundColor: 'var(--ft-color-background)',
      border: 'var(--ft-border-width) solid var(--ft-border-color)',
      borderRadius: 'var(--ft-border-radius)',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
      opacity: 'var(--ft-widget-opacity)'
    }}>
      {/* Widget Header */}
      <div style={{
        backgroundColor: 'var(--ft-color-panel)',
        borderBottom: 'var(--ft-border-width) solid var(--ft-border-color)',
        padding: '4px 8px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        minHeight: '28px',
        flexShrink: 0
      }}>
        <div
          className="widget-drag-handle"
          style={{
            color: headerColor || 'var(--ft-color-primary)',
            fontSize: 'var(--ft-font-size-body)',
            fontWeight: 'bold',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
            cursor: 'move',
            flex: 1,
            userSelect: 'none'
          }}
        >
          {displayTitle}
        </div>
        <div style={{ display: 'flex', gap: '4px', flexShrink: 0 }}>
          {onConfigure && (
            <button
              onClick={onConfigure}
              style={{
                background: 'none',
                border: 'none',
                color: 'var(--ft-color-text-muted)',
                cursor: 'pointer',
                padding: '2px',
                display: 'flex',
                alignItems: 'center'
              }}
              title={t('widgets.configure')}
            >
              <Settings size={12} />
            </button>
          )}
          {onRefresh && (
            <button
              onClick={onRefresh}
              disabled={isLoading}
              style={{
                background: 'none',
                border: 'none',
                color: isLoading ? 'var(--ft-color-text-muted)' : 'var(--ft-color-text)',
                cursor: isLoading ? 'not-allowed' : 'pointer',
                padding: '2px',
                display: 'flex',
                alignItems: 'center'
              }}
              title={t('widgets.refresh')}
            >
              <RefreshCw size={12} style={{ animation: isLoading ? 'spin 1s linear infinite' : 'none' }} />
            </button>
          )}
          {onRemove && (
            <button
              onClick={onRemove}
              style={{
                background: 'none',
                border: 'none',
                color: 'var(--ft-color-text-muted)',
                cursor: 'pointer',
                padding: '2px',
                display: 'flex',
                alignItems: 'center'
              }}
              title={t('widgets.remove')}
            >
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      {/* Widget Content */}
      <div style={{
        flex: 1,
        overflow: 'auto',
        position: 'relative'
      }}>
        {error ? (
          <div style={{
            padding: '12px',
            color: 'var(--ft-color-alert)',
            fontSize: 'var(--ft-font-size-small)',
            textAlign: 'center'
          }}>
            {t('widgets.error')}: {error}
          </div>
        ) : isLoading ? (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            height: '100%',
            gap: '8px'
          }}>
            <div style={{
              width: '30px',
              height: '30px',
              border: '3px solid var(--ft-color-text-muted)',
              borderTop: '3px solid var(--ft-color-primary)',
              borderRadius: '50%',
              animation: 'spin 1s linear infinite'
            }} />
            <div style={{
              color: 'var(--ft-color-text-muted)',
              fontSize: 'var(--ft-font-size-tiny)',
              textAlign: 'center'
            }}>
              {t('widgets.loading')}
            </div>
          </div>
        ) : (
          children
        )}
      </div>
    </div>
  );
};
