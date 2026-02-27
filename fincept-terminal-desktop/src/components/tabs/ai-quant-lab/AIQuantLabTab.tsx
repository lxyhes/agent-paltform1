/**
 * AI Quant Lab Tab - Fincept Professional Design
 * Complete Microsoft Qlib + RD-Agent integration
 * Full-featured quantitative research platform
 *
 * Libraries are pre-installed during setup - no installation screens needed.
 * Auto-initializes silently in background when tab is opened.
 */

import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Brain,
  Zap,
  TrendingUp,
  Database,
  RefreshCw,
  Settings,
  BarChart3,
  Activity,
  Sparkles,
  CheckCircle2,
  Clock,
  Sigma,
  Calculator
} from 'lucide-react';
import { TabFooter } from '@/components/common/TabFooter';
import { qlibService } from '@/services/aiQuantLab/qlibService';
import { rdAgentService } from '@/services/aiQuantLab/rdAgentService';

// Sub-components
import { FactorDiscoveryPanel } from './FactorDiscoveryPanel';
import { ModelLibraryPanel } from './ModelLibraryPanel';
import { BacktestingPanel } from './BacktestingPanel';
import { LiveSignalsPanel } from './LiveSignalsPanel';
import { FFNAnalyticsPanel } from './FFNAnalyticsPanel';
import { FunctimePanel } from './FunctimePanel';
import { FortitudoPanel } from './FortitudoPanel';
import { StatsmodelsPanel } from './StatsmodelsPanel';
import { CFAQuantPanel } from './CFAQuantPanel';
import { StatusBar } from './StatusBar';

// Fincept Professional Color Palette - Consistent across all tabs
const FINCEPT = {
  ORANGE: '#FF8800',
  WHITE: '#FFFFFF',
  RED: '#FF3B3B',
  GREEN: '#00D66F',
  GRAY: '#787878',
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
  HEADER_BG: '#1A1A1A',
  CYAN: '#00E5FF',
  YELLOW: '#FFD700',
  BLUE: '#0088FF',
  PURPLE: '#9D4EDD',
  BORDER: '#2A2A2A',
  HOVER: '#1F1F1F',
  MUTED: '#4A4A4A'
};

type ViewMode = 'factor_discovery' | 'model_library' | 'backtesting' | 'live_signals' | 'ffn_analytics' | 'functime' | 'fortitudo' | 'statsmodels' | 'cfa_quant';

export default function AIQuantLabTab() {
  const { t } = useTranslation('aiQuantLab');
  // State
  const [activeView, setActiveView] = useState<ViewMode>('factor_discovery');
  const [qlibStatus, setQlibStatus] = useState({ available: true, initialized: false });
  const [rdAgentStatus, setRDAgentStatus] = useState({ available: true, initialized: false });
  const [isInitializing, setIsInitializing] = useState(false);
  const [isInstallingDeps, setIsInstallingDeps] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const initAttemptedRef = useRef(false);

  // Auto-initialize on mount (silent, non-blocking)
  useEffect(() => {
    if (!initAttemptedRef.current) {
      initAttemptedRef.current = true;
      silentAutoInit();
    }
  }, []);

  // Silent auto-initialization - runs in background without blocking UI
  const silentAutoInit = async () => {
    setIsInitializing(true);

    // Step 1: Check and install dependencies if needed
    await checkAndInstallDependencies();

    // Step 2: Initialize both services in parallel (non-blocking)
    const initPromises: Promise<void>[] = [];

    // Qlib initialization
    initPromises.push(
      (async () => {
        try {
          const statusRes = await qlibService.checkStatus();
          if (statusRes.qlib_available && !statusRes.initialized) {
            await qlibService.initialize();
          }
          const finalStatus = await qlibService.checkStatus();
          setQlibStatus({
            available: finalStatus.qlib_available || true,
            initialized: finalStatus.initialized || false
          });
        } catch (error) {
          console.warn('[AI Quant Lab] Qlib init:', error);
          setQlibStatus({ available: true, initialized: false });
        }
      })()
    );

    // RD-Agent initialization
    initPromises.push(
      (async () => {
        try {
          const statusRes = await rdAgentService.checkStatus();
          if (statusRes.rdagent_available && !statusRes.initialized) {
            await rdAgentService.initialize();
          }
          const finalStatus = await rdAgentService.checkStatus();
          setRDAgentStatus({
            available: finalStatus.rdagent_available || true,
            initialized: finalStatus.initialized || false
          });
        } catch (error) {
          console.warn('[AI Quant Lab] RD-Agent init:', error);
          setRDAgentStatus({ available: true, initialized: false });
        }
      })()
    );

    // Wait for all initializations to complete
    await Promise.allSettled(initPromises);
    setIsInitializing(false);
  };

  // Check and install dependencies automatically
  const checkAndInstallDependencies = async () => {
    try {
      // First check current status
      const [qlibRes, rdAgentRes] = await Promise.all([
        qlibService.checkStatus(),
        rdAgentService.checkStatus()
      ]);

      const needsQlib = !qlibRes.qlib_available;
      const needsRdAgent = !rdAgentRes.rdagent_available;

      if (needsQlib || needsRdAgent) {
        console.log('[AI Quant Lab] Dependencies missing, installing...', {
          qlib: needsQlib,
          rdagent: needsRdAgent
        });
        setIsInstallingDeps(true);

        const result = await qlibService.ensureDependencies();
        console.log('[AI Quant Lab] Dependencies installation result:', result);

        if (result.success) {
          console.log('[AI Quant Lab] Dependencies installed successfully');
        } else {
          console.error('[AI Quant Lab] Failed to install dependencies:', result.error);
        }

        setIsInstallingDeps(false);
      }
    } catch (error) {
      console.error('[AI Quant Lab] Error checking/installing dependencies:', error);
      setIsInstallingDeps(false);
    }
  };

  // Manual refresh status
  const refreshStatus = async () => {
    setIsInitializing(true);
    try {
      // Check and install dependencies first if needed
      await checkAndInstallDependencies();

      const [qlibRes, rdAgentRes] = await Promise.all([
        qlibService.checkStatus(),
        rdAgentService.checkStatus()
      ]);

      setQlibStatus({
        available: qlibRes.qlib_available || true,
        initialized: qlibRes.initialized || false
      });
      setRDAgentStatus({
        available: rdAgentRes.rdagent_available || true,
        initialized: rdAgentRes.initialized || false
      });
    } catch (error) {
      console.error('[AI Quant Lab] Failed to refresh status:', error);
    } finally {
      setIsInitializing(false);
    }
  };

  const navItems = [
    { id: 'factor_discovery', label: t('views.factorDiscovery'), icon: Sparkles, description: t('descriptions.factorDiscovery') },
    { id: 'model_library', label: t('views.modelLibrary'), icon: Brain, description: t('descriptions.modelLibrary') },
    { id: 'backtesting', label: t('views.backtesting'), icon: BarChart3, description: t('descriptions.backtesting') },
    { id: 'live_signals', label: t('views.liveSignals'), icon: Activity, description: t('descriptions.liveSignals') },
    { id: 'ffn_analytics', label: t('views.ffnAnalytics'), icon: TrendingUp, description: t('descriptions.ffnAnalytics') },
    { id: 'functime', label: t('views.functime'), icon: Zap, description: t('descriptions.functime') },
    { id: 'fortitudo', label: t('views.fortitudo'), icon: Database, description: t('descriptions.fortitudo') },
    { id: 'statsmodels', label: t('views.statsmodels'), icon: Sigma, description: t('descriptions.statsmodels') },
    { id: 'cfa_quant', label: t('views.cfaQuant'), icon: Calculator, description: t('descriptions.cfaQuant') }
  ];

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: FINCEPT.DARK_BG }}>
      {/* Fincept-style Header */}
      <div
        className="flex items-center justify-between px-4 py-2.5 border-b"
        style={{ backgroundColor: FINCEPT.HEADER_BG, borderColor: FINCEPT.BORDER }}
      >
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5" style={{ backgroundColor: FINCEPT.ORANGE }}>
            <Brain size={18} color={FINCEPT.DARK_BG} />
            <span className="font-bold text-xs tracking-wider" style={{ color: FINCEPT.DARK_BG }}>
              {t('title')}
            </span>
          </div>
          <div className="h-6 w-px" style={{ backgroundColor: FINCEPT.BORDER }} />
          <span className="text-xs font-mono" style={{ color: FINCEPT.GRAY }}>
            {t('subtitle')}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {/* Qlib Status */}
          <div
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-mono"
            style={{
              backgroundColor: qlibStatus.initialized ? FINCEPT.PANEL_BG : FINCEPT.DARK_BG,
              borderLeft: `2px solid ${qlibStatus.initialized ? FINCEPT.GREEN : isInstallingDeps ? FINCEPT.BLUE : isInitializing ? FINCEPT.YELLOW : FINCEPT.GRAY}`
            }}
          >
            {qlibStatus.initialized ? (
              <CheckCircle2 size={12} color={FINCEPT.GREEN} />
            ) : isInstallingDeps ? (
              <RefreshCw size={12} color={FINCEPT.BLUE} className="animate-spin" />
            ) : isInitializing ? (
              <RefreshCw size={12} color={FINCEPT.YELLOW} className="animate-spin" />
            ) : (
              <Clock size={12} color={FINCEPT.GRAY} />
            )}
            <span style={{ color: qlibStatus.initialized ? FINCEPT.GREEN : FINCEPT.GRAY }}>
              {t('status.qlib')}
            </span>
          </div>

          {/* RD-Agent Status */}
          <div
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-mono"
            style={{
              backgroundColor: rdAgentStatus.initialized ? FINCEPT.PANEL_BG : FINCEPT.DARK_BG,
              borderLeft: `2px solid ${rdAgentStatus.initialized ? FINCEPT.GREEN : isInstallingDeps ? FINCEPT.BLUE : isInitializing ? FINCEPT.YELLOW : FINCEPT.GRAY}`
            }}
          >
            {rdAgentStatus.initialized ? (
              <CheckCircle2 size={12} color={FINCEPT.GREEN} />
            ) : isInstallingDeps ? (
              <RefreshCw size={12} color={FINCEPT.BLUE} className="animate-spin" />
            ) : isInitializing ? (
              <RefreshCw size={12} color={FINCEPT.YELLOW} className="animate-spin" />
            ) : (
              <Clock size={12} color={FINCEPT.GRAY} />
            )}
            <span style={{ color: rdAgentStatus.initialized ? FINCEPT.GREEN : FINCEPT.GRAY }}>
              {t('status.rdAgent')}
            </span>
          </div>

          <div className="h-6 w-px" style={{ backgroundColor: FINCEPT.BORDER }} />

          {/* Refresh Button */}
          <button
            onClick={refreshStatus}
            className="p-1.5 hover:bg-opacity-80 transition-colors"
            style={{ backgroundColor: 'transparent' }}
            disabled={isInitializing}
            title={t('actions.refreshStatus')}
          >
            <RefreshCw size={14} color={FINCEPT.GRAY} className={isInitializing ? 'animate-spin' : ''} />
          </button>

          {/* Settings Button */}
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-1.5 hover:bg-opacity-80 transition-colors"
            style={{ backgroundColor: 'transparent' }}
            title={t('common:settings')}
          >
            <Settings size={14} color={FINCEPT.GRAY} />
          </button>
        </div>
      </div>

      {/* Fincept-style Navigation Tabs */}
      <div
        className="flex items-center border-b"
        style={{ backgroundColor: FINCEPT.PANEL_BG, borderColor: FINCEPT.BORDER }}
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeView === item.id;

          return (
            <button
              key={item.id}
              onClick={() => setActiveView(item.id as ViewMode)}
              className="flex items-center gap-2 px-4 py-2.5 text-xs font-semibold tracking-wide transition-all relative"
              style={{
                backgroundColor: isActive ? FINCEPT.DARK_BG : 'transparent',
                color: isActive ? FINCEPT.ORANGE : FINCEPT.GRAY,
                borderBottom: isActive ? `2px solid ${FINCEPT.ORANGE}` : '2px solid transparent',
              }}
              title={item.description}
            >
              <Icon size={14} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Content Area - All panels always available, no blocking screens */}
      <div className="flex-1 overflow-hidden relative">
        {activeView === 'factor_discovery' && <FactorDiscoveryPanel />}
        {activeView === 'model_library' && <ModelLibraryPanel />}
        {activeView === 'backtesting' && <BacktestingPanel />}
        {activeView === 'live_signals' && <LiveSignalsPanel />}
        {activeView === 'ffn_analytics' && <FFNAnalyticsPanel />}
        {activeView === 'functime' && <FunctimePanel />}
        {activeView === 'fortitudo' && <FortitudoPanel />}
        {activeView === 'statsmodels' && <StatsmodelsPanel />}
        {activeView === 'cfa_quant' && <CFAQuantPanel />}
      </div>

      {/* Status Bar */}
      <StatusBar qlibStatus={qlibStatus} rdAgentStatus={rdAgentStatus} />

      {/* Footer */}
      <TabFooter tabName={t('title')} />
    </div>
  );
}

