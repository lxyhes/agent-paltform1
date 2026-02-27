import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { PortfolioSummary, portfolioService } from '../../../../services/portfolio/portfolioService';
import {
  formatPercent,
  calculateSharpeRatio,
  calculateBeta,
  calculateVolatility,
  calculateMaxDrawdown,
  calculateVaR
} from './utils';
import { FINCEPT, TYPOGRAPHY, SPACING, BORDERS, COMMON_STYLES, EFFECTS } from '../finceptStyles';

interface RiskMetricsViewProps {
  portfolioSummary: PortfolioSummary;
}

const RiskMetricsView: React.FC<RiskMetricsViewProps> = ({ portfolioSummary }) => {
  const { t } = useTranslation('portfolio');
  const [loading, setLoading] = useState(true);
  const [portfolioReturns, setPortfolioReturns] = useState<number[]>([]);
  const [portfolioValues, setPortfolioValues] = useState<number[]>([]);
  const [hoveredCard, setHoveredCard] = useState<string | null>(null);

  useEffect(() => {
    const loadRiskData = async () => {
      try {
        // Fetch portfolio snapshots for risk calculations
        const snapshots = await portfolioService.getPortfolioPerformanceHistory(
          portfolioSummary.portfolio.id,
          252 // Last ~1 year of data
        );

        if (snapshots.length > 1) {
          // Calculate daily returns from snapshots
          const returns: number[] = [];
          const values: number[] = [];

          for (let i = snapshots.length - 1; i >= 0; i--) {
            values.push(snapshots[i].total_value);

            if (i < snapshots.length - 1) {
              const prevValue = snapshots[i + 1].total_value;
              const currentValue = snapshots[i].total_value;
              const dailyReturn = (currentValue - prevValue) / prevValue;
              returns.push(dailyReturn);
            }
          }

          setPortfolioReturns(returns);
          setPortfolioValues(values);
        } else {
          // Not enough historical data
          setPortfolioReturns([]);
          setPortfolioValues([portfolioSummary.total_market_value]);
        }
      } catch (error) {
        console.error('Failed to load risk metrics data:', error);
        setPortfolioReturns([]);
        setPortfolioValues([portfolioSummary.total_market_value]);
      } finally {
        setLoading(false);
      }
    };

    loadRiskData();
  }, [portfolioSummary.portfolio.id]);

  // Calculate risk metrics from real data
  const sharpeRatio = portfolioReturns.length > 0 ? calculateSharpeRatio(portfolioReturns) : 0;
  const beta = portfolioReturns.length > 0 ? calculateBeta(portfolioReturns, portfolioReturns) : 1; // Using portfolio returns as market proxy until we have real market data
  const volatility = portfolioReturns.length > 0 ? calculateVolatility(portfolioReturns) : 0;
  const maxDrawdown = portfolioValues.length > 1 ? calculateMaxDrawdown(portfolioValues) : 0;
  const var95 = portfolioReturns.length > 0 ? calculateVaR(portfolioReturns, 0.95) : 0;

  const hasInsufficientData = portfolioReturns.length < 5;

  // Risk level determination
  const getRiskLevel = (sharpe: number) => {
    if (sharpe > 2) return { level: t('risk.levels.low'), color: FINCEPT.GREEN };
    if (sharpe > 1) return { level: t('risk.levels.moderate'), color: FINCEPT.YELLOW };
    if (sharpe > 0) return { level: t('risk.levels.high'), color: FINCEPT.ORANGE };
    return { level: t('risk.levels.veryHigh'), color: FINCEPT.RED };
  };

  const riskLevel = getRiskLevel(sharpeRatio);

  const getBetaRating = (beta: number) => {
    if (beta < 0.8) return { rating: t('risk.betaRatings.defensive'), color: FINCEPT.BLUE };
    if (beta < 1.2) return { rating: t('risk.betaRatings.neutral'), color: FINCEPT.CYAN };
    return { rating: t('risk.betaRatings.aggressive'), color: FINCEPT.ORANGE };
  };

  const betaRating = getBetaRating(beta);

  const getVolatilityRating = (vol: number) => {
    if (vol < 10) return { rating: t('risk.levels.low'), color: FINCEPT.GREEN };
    if (vol < 20) return { rating: t('risk.levels.moderate'), color: FINCEPT.YELLOW };
    if (vol < 30) return { rating: t('risk.levels.high'), color: FINCEPT.ORANGE };
    return { rating: t('risk.levels.veryHigh'), color: FINCEPT.RED };
  };

  const volatilityRating = getVolatilityRating(volatility);

  if (loading) {
    return (
      <div style={{
        height: '100%',
        backgroundColor: FINCEPT.DARK_BG,
        padding: '24px',
        textAlign: 'center',
        fontFamily: TYPOGRAPHY.MONO
      }}>
        <div style={{ color: FINCEPT.ORANGE, fontSize: '11px', marginBottom: '4px' }}>
          {t('risk.loading')}
        </div>
        <div style={{ color: FINCEPT.GRAY, fontSize: '10px' }}>
          {t('risk.calculating')}
        </div>
      </div>
    );
  }

  return (
    <div style={{
      height: '100%',
      backgroundColor: FINCEPT.DARK_BG,
      padding: '12px',
      overflow: 'auto',
      fontFamily: TYPOGRAPHY.MONO
    }}>
      <div style={{
        ...COMMON_STYLES.sectionHeader,
        padding: '12px',
        backgroundColor: FINCEPT.HEADER_BG,
        borderBottom: BORDERS.STANDARD,
        marginBottom: '16px',
        borderRadius: '2px'
      }}>
        {t('risk.title').toUpperCase()} {hasInsufficientData && t('risk.limitedData').toUpperCase()}
      </div>

      {hasInsufficientData && (
        <div style={{
          padding: '8px',
          marginBottom: '12px',
          backgroundColor: 'rgba(255,136,0,0.1)',
          border: `1px solid ${FINCEPT.ORANGE}`,
          borderRadius: '2px',
          fontSize: '10px',
          color: FINCEPT.ORANGE
        }}>
          [WARN] <strong>{t('risk.insufficientData')}</strong>
          {' '}{t('risk.dataPoints')}: {portfolioReturns.length}. {t('risk.metricsPreliminary')}
        </div>
      )}

      {/* Risk Overview Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(3, 1fr)',
        gap: '12px',
        marginBottom: '24px'
      }}>
        {/* Overall Risk Level */}
        <div
          style={{
            padding: '12px',
            backgroundColor: hoveredCard === 'risk' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
            border: `2px solid ${riskLevel.color}`,
            borderRadius: '2px',
            transition: EFFECTS.TRANSITION_STANDARD
          }}
          onMouseEnter={() => setHoveredCard('risk')}
          onMouseLeave={() => setHoveredCard(null)}
        >
          <div style={{
            color: FINCEPT.GRAY,
            fontSize: '9px',
            fontWeight: 700,
            letterSpacing: '0.5px',
            textTransform: 'uppercase',
            marginBottom: '4px'
          }}>{t('risk.metrics.overallRisk').toUpperCase()}</div>
          <div style={{
            color: riskLevel.color,
            fontSize: '16px',
            fontWeight: 700,
            marginBottom: '2px'
          }}>
            {riskLevel.level}
          </div>
          <div style={{ color: FINCEPT.GRAY, fontSize: '9px' }}>
            {t('risk.metrics.sharpeRatio')}: {sharpeRatio.toFixed(2)}
          </div>
        </div>

        {/* Beta Rating */}
        <div
          style={{
            padding: '12px',
            backgroundColor: hoveredCard === 'beta-overview' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
            border: `2px solid ${betaRating.color}`,
            borderRadius: '2px',
            transition: EFFECTS.TRANSITION_STANDARD
          }}
          onMouseEnter={() => setHoveredCard('beta-overview')}
          onMouseLeave={() => setHoveredCard(null)}
        >
          <div style={{
            color: FINCEPT.GRAY,
            fontSize: '9px',
            fontWeight: 700,
            letterSpacing: '0.5px',
            textTransform: 'uppercase',
            marginBottom: '4px'
          }}>{t('risk.metrics.marketSensitivity').toUpperCase()}</div>
          <div style={{
            color: betaRating.color,
            fontSize: '16px',
            fontWeight: 700,
            marginBottom: '2px'
          }}>
            {betaRating.rating}
          </div>
          <div style={{ color: FINCEPT.GRAY, fontSize: '9px' }}>
            {t('risk.metrics.beta')}: {beta.toFixed(2)}
          </div>
        </div>

        {/* Volatility Rating */}
        <div
          style={{
            padding: '12px',
            backgroundColor: hoveredCard === 'vol-overview' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
            border: `2px solid ${volatilityRating.color}`,
            borderRadius: '2px',
            transition: EFFECTS.TRANSITION_STANDARD
          }}
          onMouseEnter={() => setHoveredCard('vol-overview')}
          onMouseLeave={() => setHoveredCard(null)}
        >
          <div style={{
            color: FINCEPT.GRAY,
            fontSize: '9px',
            fontWeight: 700,
            letterSpacing: '0.5px',
            textTransform: 'uppercase',
            marginBottom: '4px'
          }}>{t('risk.metrics.volatility').toUpperCase()}</div>
          <div style={{
            color: volatilityRating.color,
            fontSize: '16px',
            fontWeight: 700,
            marginBottom: '2px'
          }}>
            {volatilityRating.rating}
          </div>
          <div style={{ color: FINCEPT.GRAY, fontSize: '9px' }}>
            {t('risk.annualized')}: {volatility.toFixed(2)}%
          </div>
        </div>
      </div>

      {/* Detailed Metrics Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '24px' }}>
        {/* Left Column - Return Metrics */}
        <div>
          <div style={{
            color: FINCEPT.ORANGE,
            fontSize: '11px',
            fontWeight: 700,
            letterSpacing: '0.5px',
            textTransform: 'uppercase',
            marginBottom: '8px',
            paddingBottom: '4px',
            borderBottom: `1px solid ${FINCEPT.ORANGE}`
          }}>
            {t('risk.riskAdjustedReturns').toUpperCase()}
          </div>

          {/* Sharpe Ratio */}
          <div
            style={{
              padding: '8px',
              marginBottom: '8px',
              backgroundColor: hoveredCard === 'sharpe' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
              border: BORDERS.STANDARD,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('sharpe')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: FINCEPT.CYAN,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.sharpeRatio').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.sharpeRatio')}
                </div>
              </div>
              <div style={{
                color: sharpeRatio > 1 ? FINCEPT.GREEN : sharpeRatio > 0 ? FINCEPT.YELLOW : FINCEPT.RED,
                fontSize: '16px',
                fontWeight: 700
              }}>
                {sharpeRatio.toFixed(3)}
              </div>
            </div>
            <div style={{ marginTop: '4px', fontSize: '9px', color: FINCEPT.GRAY }}>
              {'> 2: '}{t('risk.levels.excellent')}{' | 1-2: '}{t('risk.levels.good')}{' | 0-1: '}{t('risk.levels.fair')}{' | < 0: '}{t('risk.levels.poor')}
            </div>
          </div>

          {/* Beta */}
          <div
            style={{
              padding: '8px',
              marginBottom: '8px',
              backgroundColor: hoveredCard === 'beta' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
              border: BORDERS.STANDARD,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('beta')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: FINCEPT.CYAN,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.beta').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.beta')}
                </div>
              </div>
              <div style={{ color: betaRating.color, fontSize: '16px', fontWeight: 700 }}>
                {beta.toFixed(3)}
              </div>
            </div>
            <div style={{ marginTop: '4px', fontSize: '9px', color: FINCEPT.GRAY }}>
              {'< 1: '}{t('risk.lessVolatile')}{' | 1: '}{t('risk.marketNeutral')}{' | > 1: '}{t('risk.moreVolatile')}
            </div>
          </div>

          {/* Volatility */}
          <div
            style={{
              padding: '8px',
              backgroundColor: hoveredCard === 'volatility' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
              border: BORDERS.STANDARD,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('volatility')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: FINCEPT.CYAN,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.volatility').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.volatility')}
                </div>
              </div>
              <div style={{ color: volatilityRating.color, fontSize: '16px', fontWeight: 700 }}>
                {volatility.toFixed(2)}%
              </div>
            </div>
            <div style={{ marginTop: '4px', fontSize: '9px', color: FINCEPT.GRAY }}>
              {t('risk.lowerVolatility')}
            </div>
          </div>
        </div>

        {/* Right Column - Risk Metrics */}
        <div>
          <div style={{
            color: FINCEPT.ORANGE,
            fontSize: '11px',
            fontWeight: 700,
            letterSpacing: '0.5px',
            textTransform: 'uppercase',
            marginBottom: '8px',
            paddingBottom: '4px',
            borderBottom: `1px solid ${FINCEPT.ORANGE}`
          }}>
            {t('risk.downsideRiskMetrics').toUpperCase()}
          </div>

          {/* Maximum Drawdown */}
          <div
            style={{
              padding: '8px',
              marginBottom: '8px',
              backgroundColor: hoveredCard === 'drawdown' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
              border: BORDERS.STANDARD,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('drawdown')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: FINCEPT.CYAN,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.maxDrawdown').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.maxDrawdown')}
                </div>
              </div>
              <div style={{
                color: maxDrawdown > 20 ? FINCEPT.RED : maxDrawdown > 10 ? FINCEPT.ORANGE : FINCEPT.GREEN,
                fontSize: '16px',
                fontWeight: 700
              }}>
                -{maxDrawdown.toFixed(2)}%
              </div>
            </div>
            <div style={{ marginTop: '4px', fontSize: '9px', color: FINCEPT.GRAY }}>
              {t('risk.maximumLoss')}
            </div>
          </div>

          {/* Value at Risk */}
          <div
            style={{
              padding: '8px',
              marginBottom: '8px',
              backgroundColor: hoveredCard === 'var' ? FINCEPT.HOVER : FINCEPT.PANEL_BG,
              border: BORDERS.STANDARD,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('var')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: FINCEPT.CYAN,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.var95').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.var')}
                </div>
              </div>
              <div style={{
                color: var95 < -0.03 ? FINCEPT.RED : var95 < -0.02 ? FINCEPT.ORANGE : FINCEPT.YELLOW,
                fontSize: '16px',
                fontWeight: 700
              }}>
                {(var95 * 100).toFixed(2)}%
              </div>
            </div>
            <div style={{ marginTop: '4px', fontSize: '9px', color: FINCEPT.GRAY }}>
              {t('risk.varDescription')}
            </div>
          </div>

          {/* Risk Score */}
          <div
            style={{
              padding: '8px',
              backgroundColor: hoveredCard === 'composite' ? 'rgba(255,59,59,0.08)' : 'rgba(255,59,59,0.05)',
              border: `2px solid ${riskLevel.color}`,
              borderRadius: '2px',
              transition: EFFECTS.TRANSITION_STANDARD
            }}
            onMouseEnter={() => setHoveredCard('composite')}
            onMouseLeave={() => setHoveredCard(null)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{
                  color: riskLevel.color,
                  fontSize: '10px',
                  fontWeight: 700,
                  letterSpacing: '0.5px',
                  textTransform: 'uppercase'
                }}>{t('risk.metrics.compositeRisk').toUpperCase()}</div>
                <div style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '2px' }}>
                  {t('risk.descriptions.composite')}
                </div>
              </div>
              <div style={{ color: riskLevel.color, fontSize: '16px', fontWeight: 700 }}>
                {((1 / (sharpeRatio + 1)) * 100).toFixed(0)}/100
              </div>
            </div>
            <div style={{ marginTop: '4px' }}>
              <div style={{
                width: '100%',
                height: '8px',
                backgroundColor: FINCEPT.HOVER,
                borderRadius: '2px',
                overflow: 'hidden'
              }}>
                <div style={{
                  width: `${(1 / (sharpeRatio + 1)) * 100}%`,
                  height: '100%',
                  backgroundColor: riskLevel.color,
                  transition: 'width 0.3s'
                }} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Risk Recommendations */}
      <div style={{
        padding: '12px',
        backgroundColor: 'rgba(255,136,0,0.05)',
        border: `1px solid ${FINCEPT.ORANGE}`,
        borderRadius: '2px'
      }}>
        <div style={{
          color: FINCEPT.ORANGE,
          fontSize: '11px',
          fontWeight: 700,
          letterSpacing: '0.5px',
          textTransform: 'uppercase',
          marginBottom: '8px'
        }}>
          {t('risk.recommendations.title').toUpperCase()}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
          {sharpeRatio < 1 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(255,59,59,0.1)',
              borderRadius: '2px'
            }}>
              [WARN] <strong>{t('risk.recommendations.lowSharpe')}</strong>
            </div>
          )}
          {beta > 1.5 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(255,136,0,0.1)',
              borderRadius: '2px'
            }}>
              [WARN] <strong>{t('risk.recommendations.highBeta')}</strong>
            </div>
          )}
          {volatility > 25 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(255,59,59,0.1)',
              borderRadius: '2px'
            }}>
              [WARN] <strong>{t('risk.recommendations.highVolatility')}</strong>
            </div>
          )}
          {maxDrawdown > 20 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(255,59,59,0.1)',
              borderRadius: '2px'
            }}>
              [WARN] <strong>{t('risk.recommendations.largeDrawdown')}</strong>
            </div>
          )}
          {sharpeRatio > 2 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(0,214,111,0.1)',
              borderRadius: '2px'
            }}>
              [OK] <strong>{t('risk.recommendations.excellentSharpe')}</strong>
            </div>
          )}
          {beta >= 0.8 && beta <= 1.2 && (
            <div style={{
              fontSize: '10px',
              color: FINCEPT.WHITE,
              padding: '4px',
              backgroundColor: 'rgba(0,229,255,0.1)',
              borderRadius: '2px'
            }}>
              [OK] <strong>{t('risk.recommendations.balancedBeta')}</strong>
            </div>
          )}
        </div>
      </div>

      {/* Disclaimer */}
      <div style={{
        marginTop: '12px',
        padding: '8px',
        backgroundColor: FINCEPT.HOVER,
        border: BORDERS.STANDARD,
        borderRadius: '2px',
        fontSize: '9px',
        color: FINCEPT.GRAY
      }}>
        <strong style={{ color: FINCEPT.ORANGE }}>{t('risk.disclaimer')}</strong>
        {hasInsufficientData && ' ' + t('risk.moreDataNeeded')}
        {' '}{t('risk.betaNote')}
        {' '}{t('risk.pastPerformance')}
      </div>
    </div>
  );
};

export default RiskMetricsView;
