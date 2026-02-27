/**
 * Portfolio Metrics Panel
 *
 * Displays comprehensive portfolio analytics including returns,
 * risk metrics (Sharpe, Sortino), and performance statistics.
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import {
  TrendingUp, TrendingDown, BarChart3, RefreshCw,
  Target, AlertTriangle, Award, Percent, Loader2,
  ChevronDown, ChevronUp, Info,
} from 'lucide-react';
import {
  alphaArenaEnhancedService,
  type PortfolioMetrics,
} from '../services/alphaArenaEnhancedService';

const COLORS = {
  ORANGE: '#FF8800',
  WHITE: '#FFFFFF',
  RED: '#FF3B3B',
  GREEN: '#00D66F',
  BLUE: '#3B82F6',
  YELLOW: '#EAB308',
  PURPLE: '#8B5CF6',
  GRAY: '#787878',
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
  CARD_BG: '#0A0A0A',
  BORDER: '#2A2A2A',
};

interface PortfolioMetricsPanelProps {
  competitionId: string;
  modelName?: string;
  onModelSelect?: (model: string) => void;
}

interface MetricCardProps {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  color?: string;
  tooltip?: string;
  isPercentage?: boolean;
}

const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  icon,
  color = COLORS.WHITE,
  tooltip,
  isPercentage = false,
}) => {
  const [showTooltip, setShowTooltip] = useState(false);

  const displayValue = typeof value === 'number'
    ? isPercentage
      ? `${(value * 100).toFixed(2)}%`
      : value.toFixed(2)
    : value;

  return (
    <div
      className="p-3 rounded-lg relative"
      style={{ backgroundColor: COLORS.CARD_BG }}
      onMouseEnter={() => setShowTooltip(true)}
      onMouseLeave={() => setShowTooltip(false)}
    >
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs" style={{ color: COLORS.GRAY }}>{label}</span>
        <div style={{ color }}>{icon}</div>
      </div>
      <div className="text-lg font-bold" style={{ color }}>
        {displayValue}
      </div>
      {tooltip && showTooltip && (
        <div
          className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-2 py-1 rounded text-xs whitespace-nowrap z-10"
          style={{ backgroundColor: COLORS.BORDER, color: COLORS.WHITE }}
        >
          {tooltip}
        </div>
      )}
    </div>
  );
};

const PortfolioMetricsPanel: React.FC<PortfolioMetricsPanelProps> = ({
  competitionId,
  modelName,
  onModelSelect,
}) => {
  const { t } = useTranslation('alphaArena');
  const [metrics, setMetrics] = useState<PortfolioMetrics | null>(null);
  const [allMetrics, setAllMetrics] = useState<Record<string, PortfolioMetrics> | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedModel, setSelectedModel] = useState<string | null>(modelName || null);
  const [expandedSection, setExpandedSection] = useState<string | null>('returns');

  const fetchMetrics = useCallback(async () => {
    if (!competitionId) return;

    setIsLoading(true);
    setError(null);
    try {
      const result = await alphaArenaEnhancedService.getPortfolioMetrics(
        competitionId,
        selectedModel || undefined
      );

      if (result.success && result.metrics) {
        if (selectedModel) {
          setMetrics(result.metrics as PortfolioMetrics);
          setAllMetrics(null);
        } else {
          setAllMetrics(result.metrics as Record<string, PortfolioMetrics>);
          setMetrics(null);
        }
      } else {
        setError(result.error || t('metrics.fetchFailed'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t('metrics.fetchFailed'));
    } finally {
      setIsLoading(false);
    }
  }, [competitionId, selectedModel, t]);

  useEffect(() => {
    fetchMetrics();
  }, [fetchMetrics]);

  const handleModelChange = (model: string | null) => {
    setSelectedModel(model);
    onModelSelect?.(model || '');
  };

  const toggleSection = (section: string) => {
    setExpandedSection(expandedSection === section ? null : section);
  };

  const getReturnColor = (value: number) => {
    if (value > 0) return COLORS.GREEN;
    if (value < 0) return COLORS.RED;
    return COLORS.GRAY;
  };

  const renderMetricsSection = (metricsData: PortfolioMetrics) => (
    <>
      {/* Returns Section */}
      <div className="border-b" style={{ borderColor: COLORS.BORDER }}>
        <button
          onClick={() => toggleSection('returns')}
          className="w-full px-4 py-2 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <TrendingUp size={14} style={{ color: COLORS.GREEN }} />
            <span className="text-sm font-medium" style={{ color: COLORS.WHITE }}>{t('metrics.returns')}</span>
          </div>
          {expandedSection === 'returns' ? (
            <ChevronUp size={14} style={{ color: COLORS.GRAY }} />
          ) : (
            <ChevronDown size={14} style={{ color: COLORS.GRAY }} />
          )}
        </button>
        {expandedSection === 'returns' && (
          <div className="px-4 pb-3 grid grid-cols-2 gap-2">
            <MetricCard
              label={t('metrics.totalReturn')}
              value={metricsData.total_return}
              icon={<Percent size={14} />}
              color={getReturnColor(metricsData.total_return)}
              isPercentage
              tooltip={t('metrics.totalReturnTooltip')}
            />
            <MetricCard
              label={t('metrics.winRate')}
              value={metricsData.win_rate}
              icon={<Target size={14} />}
              color={metricsData.win_rate > 0.5 ? COLORS.GREEN : COLORS.RED}
              isPercentage
              tooltip={t('metrics.winRateTooltip')}
            />
            <MetricCard
              label={t('metrics.profitFactor')}
              value={metricsData.profit_factor}
              icon={<Award size={14} />}
              color={metricsData.profit_factor > 1 ? COLORS.GREEN : COLORS.RED}
              tooltip={t('metrics.profitFactorTooltip')}
            />
            <MetricCard
              label={t('metrics.expectancy')}
              value={`$${metricsData.expectancy.toFixed(2)}`}
              icon={<BarChart3 size={14} />}
              color={metricsData.expectancy > 0 ? COLORS.GREEN : COLORS.RED}
              tooltip={t('metrics.expectancyTooltip')}
            />
          </div>
        )}
      </div>

      {/* Risk Metrics Section */}
      <div className="border-b" style={{ borderColor: COLORS.BORDER }}>
        <button
          onClick={() => toggleSection('risk')}
          className="w-full px-4 py-2 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <AlertTriangle size={14} style={{ color: COLORS.YELLOW }} />
            <span className="text-sm font-medium" style={{ color: COLORS.WHITE }}>{t('metrics.riskMetrics')}</span>
          </div>
          {expandedSection === 'risk' ? (
            <ChevronUp size={14} style={{ color: COLORS.GRAY }} />
          ) : (
            <ChevronDown size={14} style={{ color: COLORS.GRAY }} />
          )}
        </button>
        {expandedSection === 'risk' && (
          <div className="px-4 pb-3 grid grid-cols-2 gap-2">
            <MetricCard
              label={t('metrics.sharpeRatio')}
              value={metricsData.sharpe_ratio}
              icon={<BarChart3 size={14} />}
              color={metricsData.sharpe_ratio > 1 ? COLORS.GREEN : metricsData.sharpe_ratio > 0 ? COLORS.YELLOW : COLORS.RED}
              tooltip={t('metrics.sharpeRatioTooltip')}
            />
            <MetricCard
              label={t('metrics.sortinoRatio')}
              value={metricsData.sortino_ratio}
              icon={<BarChart3 size={14} />}
              color={metricsData.sortino_ratio > 1 ? COLORS.GREEN : metricsData.sortino_ratio > 0 ? COLORS.YELLOW : COLORS.RED}
              tooltip={t('metrics.sortinoRatioTooltip')}
            />
            <MetricCard
              label={t('metrics.maxDrawdown')}
              value={metricsData.max_drawdown_pct}
              icon={<TrendingDown size={14} />}
              color={COLORS.RED}
              isPercentage
              tooltip={t('metrics.maxDrawdownTooltip')}
            />
            <MetricCard
              label={t('metrics.volatility')}
              value={metricsData.volatility}
              icon={<AlertTriangle size={14} />}
              color={metricsData.volatility > 0.3 ? COLORS.RED : COLORS.YELLOW}
              isPercentage
              tooltip={t('metrics.volatilityTooltip')}
            />
          </div>
        )}
      </div>

      {/* Trade Statistics Section */}
      <div>
        <button
          onClick={() => toggleSection('trades')}
          className="w-full px-4 py-2 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <BarChart3 size={14} style={{ color: COLORS.BLUE }} />
            <span className="text-sm font-medium" style={{ color: COLORS.WHITE }}>{t('metrics.tradeStatistics')}</span>
          </div>
          {expandedSection === 'trades' ? (
            <ChevronUp size={14} style={{ color: COLORS.GRAY }} />
          ) : (
            <ChevronDown size={14} style={{ color: COLORS.GRAY }} />
          )}
        </button>
        {expandedSection === 'trades' && (
          <div className="px-4 pb-3">
            <div className="grid grid-cols-3 gap-2 mb-3">
              <div className="text-center p-2 rounded" style={{ backgroundColor: COLORS.CARD_BG }}>
                <div className="text-lg font-bold" style={{ color: COLORS.WHITE }}>
                  {metricsData.total_trades}
                </div>
                <div className="text-xs" style={{ color: COLORS.GRAY }}>{t('metrics.total')}</div>
              </div>
              <div className="text-center p-2 rounded" style={{ backgroundColor: COLORS.GREEN + '10' }}>
                <div className="text-lg font-bold" style={{ color: COLORS.GREEN }}>
                  {metricsData.winning_trades}
                </div>
                <div className="text-xs" style={{ color: COLORS.GRAY }}>{t('metrics.wins')}</div>
              </div>
              <div className="text-center p-2 rounded" style={{ backgroundColor: COLORS.RED + '10' }}>
                <div className="text-lg font-bold" style={{ color: COLORS.RED }}>
                  {metricsData.losing_trades}
                </div>
                <div className="text-xs" style={{ color: COLORS.GRAY }}>{t('metrics.losses')}</div>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <MetricCard
                label={t('metrics.avgWin')}
                value={`$${metricsData.avg_win.toFixed(2)}`}
                icon={<TrendingUp size={14} />}
                color={COLORS.GREEN}
              />
              <MetricCard
                label={t('metrics.avgLoss')}
                value={`$${metricsData.avg_loss.toFixed(2)}`}
                icon={<TrendingDown size={14} />}
                color={COLORS.RED}
              />
            </div>
          </div>
        )}
      </div>
    </>
  );

  if (isLoading) {
    return (
      <div className="bg-[#0F0F0F] rounded-lg p-4 border border-[#2A2A2A]">
        <div className="flex items-center justify-center py-8">
          <Loader2 className="w-8 h-8 animate-spin text-[#FF8800]" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-[#0F0F0F] rounded-lg p-4 border border-[#2A2A2A]">
        <div className="text-red-400 text-sm text-center py-4">{error}</div>
      </div>
    );
  }

  return (
    <div className="bg-[#0F0F0F] rounded-lg border border-[#2A2A2A] overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-[#2A2A2A] flex items-center justify-between">
        <h3 className="text-white font-semibold">{t('metrics.title')}</h3>
        <button
          onClick={fetchMetrics}
          className="p-1.5 rounded hover:bg-[#2A2A2A] text-[#787878] hover:text-white transition-colors"
          title={t('metrics.refresh')}
        >
          <RefreshCw size={16} />
        </button>
      </div>

      {/* Model Selector */}
      {allMetrics && Object.keys(allMetrics).length > 0 && (
        <div className="px-4 py-2 border-b border-[#2A2A2A]">
          <select
            value={selectedModel || ''}
            onChange={(e) => handleModelChange(e.target.value || null)}
            className="w-full bg-[#1A1A1A] border border-[#2A2A2A] rounded px-3 py-2 text-sm text-white focus:outline-none focus:border-[#FF8800]"
          >
            <option value="">{t('metrics.allModels')}</option>
            {Object.keys(allMetrics).map((model) => (
              <option key={model} value={model}>{model}</option>
            ))}
          </select>
        </div>
      )}

      {/* Metrics Content */}
      <div className="divide-y divide-[#2A2A2A]">
        {metrics && renderMetricsSection(metrics)}
        {allMetrics && selectedModel && allMetrics[selectedModel] && renderMetricsSection(allMetrics[selectedModel])}
        {allMetrics && !selectedModel && (
          <div className="p-4 text-center text-[#787878] text-sm">
            {t('metrics.selectModel')}
          </div>
        )}
      </div>
    </div>
  );
};

export default PortfolioMetricsPanel;
