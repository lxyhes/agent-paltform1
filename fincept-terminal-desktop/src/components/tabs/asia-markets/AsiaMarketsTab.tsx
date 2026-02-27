/**
 * Asia Markets Tab - Fincept Terminal Professional Edition
 *
 * Comprehensive market data interface for Asian exchanges with 398+ stock endpoints
 * Organized into 8 data categories: Realtime, Historical, Financial, Holders, Funds, Board, Margin, Hot
 * Design matches EquityTradingTab for consistent professional terminal experience
 */

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { useTerminalTheme } from '@/contexts/ThemeContext';
import { AKShareAPI, AKShareResponse } from '@/services/akshareApi';
import { APP_VERSION } from '@/constants/version';
import { invoke } from '@tauri-apps/api/core';
import { TabFooter } from '@/components/common/TabFooter';
import {
  Search, TrendingUp, TrendingDown, Activity, RefreshCw, AlertCircle, Database,
  Globe, BarChart3, DollarSign, Building2, Zap, Clock, ChevronDown, ChevronUp,
  Maximize2, Minimize2, Settings, Filter, Download, Copy, Table, Code,
  ArrowUpDown, X, Bookmark, BookmarkCheck, History, FileText, Users,
  ArrowRightLeft, LayoutGrid, Percent, Flame, PieChart, Briefcase,
  TrendingUp as TrendUp, Wifi, WifiOff, ChevronRight, Eye, Play
} from 'lucide-react';

// Fincept Professional Color Palette (matching EquityTradingTab)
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

// Stock data categories with their scripts and icons
const getStockCategories = (t: any) => [
  {
    id: 'realtime',
    name: t('categories.realtime.name'),
    script: 'akshare_stocks_realtime.py',
    icon: Activity,
    color: FINCEPT.GREEN,
    description: t('categories.realtime.description')
  },
  {
    id: 'historical',
    name: t('categories.historical.name'),
    script: 'akshare_stocks_historical.py',
    icon: Clock,
    color: FINCEPT.BLUE,
    description: t('categories.historical.description')
  },
  {
    id: 'financial',
    name: t('categories.financial.name'),
    script: 'akshare_stocks_financial.py',
    icon: FileText,
    color: FINCEPT.PURPLE,
    description: t('categories.financial.description')
  },
  {
    id: 'holders',
    name: t('categories.holders.name'),
    script: 'akshare_stocks_holders.py',
    icon: Users,
    color: FINCEPT.YELLOW,
    description: t('categories.holders.description')
  },
  {
    id: 'funds',
    name: t('categories.funds.name'),
    script: 'akshare_stocks_funds.py',
    icon: ArrowRightLeft,
    color: FINCEPT.RED,
    description: t('categories.funds.description')
  },
  {
    id: 'board',
    name: t('categories.board.name'),
    script: 'akshare_stocks_board.py',
    icon: LayoutGrid,
    color: FINCEPT.CYAN,
    description: t('categories.board.description')
  },
  {
    id: 'margin',
    name: t('categories.margin.name'),
    script: 'akshare_stocks_margin.py',
    icon: Percent,
    color: FINCEPT.ORANGE,
    description: t('categories.margin.description')
  },
  {
    id: 'hot',
    name: t('categories.hot.name'),
    script: 'akshare_stocks_hot.py',
    icon: Flame,
    color: '#FF6B6B',
    description: t('categories.hot.description')
  }
];

// Market region tabs
const getMarketRegions = (t: any) => [
  { id: 'CN_A', name: t('regions.CN_A'), flag: '🇨🇳' },
  { id: 'CN_B', name: t('regions.CN_B'), flag: '🇨🇳' },
  { id: 'HK', name: t('regions.HK'), flag: '🇭🇰' },
  { id: 'US', name: t('regions.US'), flag: '🇺🇸' }
];

type MarketRegion = 'CN_A' | 'CN_B' | 'HK' | 'US';
type ViewMode = 'table' | 'json';
type BottomPanelTab = 'data' | 'favorites' | 'history';

interface EndpointInfo {
  name: string;
  description: string;
  category: string;
  requiresSymbol?: boolean;
}

interface QueryHistoryItem {
  id: string;
  script: string;
  endpoint: string;
  timestamp: number;
  success: boolean;
  count?: number;
}

interface FavoriteEndpoint {
  script: string;
  endpoint: string;
  name: string;
}

const AsiaMarketsTab: React.FC = () => {
  const { theme } = useTerminalTheme();
  const { t } = useTranslation('asiaMarkets');

  // Get translated constants
  const STOCK_CATEGORIES = useMemo(() => getStockCategories(t), [t]);
  const MARKET_REGIONS = useMemo(() => getMarketRegions(t), [t]);

  // Time state
  const [currentTime, setCurrentTime] = useState(new Date());

  // Category & endpoint selection
  const [activeCategory, setActiveCategory] = useState(STOCK_CATEGORIES[0]);
  const [endpoints, setEndpoints] = useState<string[]>([]);
  const [categories, setCategories] = useState<Record<string, string[]>>({});
  const [selectedEndpoint, setSelectedEndpoint] = useState<string | null>(null);
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());

  // Market region
  const [activeRegion, setActiveRegion] = useState<MarketRegion>('CN_A');

  // Search & filter
  const [searchQuery, setSearchQuery] = useState('');
  const [symbolInput, setSymbolInput] = useState('');

  // Data states
  const [loading, setLoading] = useState(false);
  const [loadingEndpoints, setLoadingEndpoints] = useState(false);
  const [data, setData] = useState<any[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [responseInfo, setResponseInfo] = useState<{ count: number; timestamp: number; source?: string } | null>(null);

  // View state
  const [viewMode, setViewMode] = useState<ViewMode>('table');
  const [sortColumn, setSortColumn] = useState<string | null>(null);
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc');

  // UI state
  const [isBottomPanelMinimized, setIsBottomPanelMinimized] = useState(false);
  const [activeBottomTab, setActiveBottomTab] = useState<BottomPanelTab>('data');
  const [showSettings, setShowSettings] = useState(false);

  // History & Favorites
  const [queryHistory, setQueryHistory] = useState<QueryHistoryItem[]>([]);
  const [favorites, setFavorites] = useState<FavoriteEndpoint[]>([]);

  // Database status
  const [dbStatus, setDbStatus] = useState<{ exists: boolean; lastUpdated: string | null }>({ exists: false, lastUpdated: null });

  // Update clock
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  // Check database status on mount
  useEffect(() => {
    checkDatabaseStatus();
    loadFavoritesAndHistory();
  }, []);

  // Load endpoints when category changes
  useEffect(() => {
    loadEndpoints(activeCategory.script);
  }, [activeCategory]);

  const checkDatabaseStatus = async () => {
    try {
      const result = await invoke<{ exists: boolean; last_updated: string | null }>('check_akshare_db_status');
      setDbStatus({ exists: result.exists, lastUpdated: result.last_updated });
    } catch (err) {
      console.error('Failed to check DB status:', err);
    }
  };

  const loadFavoritesAndHistory = () => {
    try {
      const savedFavorites = localStorage.getItem('akshare_stock_favorites');
      if (savedFavorites) setFavorites(JSON.parse(savedFavorites));

      const savedHistory = localStorage.getItem('akshare_stock_history');
      if (savedHistory) setQueryHistory(JSON.parse(savedHistory).slice(0, 50));
    } catch (e) {
      console.error('Failed to load favorites/history:', e);
    }
  };

  const buildDatabase = async () => {
    if (dbStatus.exists && dbStatus.lastUpdated) {
      const lastUpdate = new Date(dbStatus.lastUpdated);
      const today = new Date();
      if (lastUpdate.toDateString() === today.toDateString()) {
        if (!window.confirm(`Database was already built today.\nRebuild anyway? (10-15 minutes)`)) return;
      }
    }

    setLoading(true);
    setError(null);
    try {
      await invoke('build_akshare_database');
      await checkDatabaseStatus();
      alert('Database built successfully!');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to build database');
    } finally {
      setLoading(false);
    }
  };

  const loadEndpoints = async (script: string) => {
    setLoadingEndpoints(true);
    setEndpoints([]);
    setCategories({});
    try {
      const response = await AKShareAPI.getEndpoints(script);
      if (response.success && response.data) {
        const endpointData = response.data as any;
        setEndpoints(endpointData.available_endpoints || []);
        setCategories(endpointData.categories || {});
        // Auto-expand first category
        if (endpointData.categories) {
          const firstCategory = Object.keys(endpointData.categories)[0];
          if (firstCategory) {
            setExpandedCategories(new Set([firstCategory]));
          }
        }
      }
    } catch (err) {
      console.error('Failed to load endpoints:', err);
    } finally {
      setLoadingEndpoints(false);
    }
  };

  const executeQuery = async (script: string, endpoint: string, symbol?: string) => {
    setLoading(true);
    setError(null);
    setData(null);
    setResponseInfo(null);
    setSelectedEndpoint(endpoint);

    try {
      const args = symbol ? [symbol] : undefined;
      const response = await AKShareAPI.query(script, endpoint, args);

      // Add to history
      const historyItem: QueryHistoryItem = {
        id: `${Date.now()}`,
        script,
        endpoint,
        timestamp: Date.now(),
        success: response.success,
        count: response.count
      };
      const newHistory = [historyItem, ...queryHistory.slice(0, 49)];
      setQueryHistory(newHistory);
      localStorage.setItem('akshare_stock_history', JSON.stringify(newHistory));

      if (response.success && response.data) {
        const dataArray = Array.isArray(response.data) ? response.data : [response.data];
        setData(dataArray);
        setResponseInfo({
          count: response.count || dataArray.length,
          timestamp: response.timestamp || Date.now(),
          source: response.source
        });
      } else {
        setError(typeof response.error === 'string' ? response.error : JSON.stringify(response.error));
      }
    } catch (err: any) {
      setError(err.message || 'Query failed');
    } finally {
      setLoading(false);
    }
  };

  const toggleFavorite = (script: string, endpoint: string) => {
    const exists = favorites.some(f => f.script === script && f.endpoint === endpoint);
    let newFavorites: FavoriteEndpoint[];

    if (exists) {
      newFavorites = favorites.filter(f => !(f.script === script && f.endpoint === endpoint));
    } else {
      newFavorites = [...favorites, { script, endpoint, name: endpoint }];
    }

    setFavorites(newFavorites);
    localStorage.setItem('akshare_stock_favorites', JSON.stringify(newFavorites));
  };

  const isFavorite = (script: string, endpoint: string) => {
    return favorites.some(f => f.script === script && f.endpoint === endpoint);
  };

  const toggleCategory = (category: string) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(category)) {
      newExpanded.delete(category);
    } else {
      newExpanded.add(category);
    }
    setExpandedCategories(newExpanded);
  };

  // Filter endpoints by search query
  const filteredEndpoints = useMemo(() => {
    if (!searchQuery) return endpoints;
    const query = searchQuery.toLowerCase();
    return endpoints.filter(e => e.toLowerCase().includes(query));
  }, [endpoints, searchQuery]);

  // Get filtered categories
  const filteredCategories = useMemo(() => {
    if (!searchQuery) return categories;
    const query = searchQuery.toLowerCase();
    const filtered: Record<string, string[]> = {};

    for (const [cat, eps] of Object.entries(categories)) {
      const matchingEps = eps.filter(e => e.toLowerCase().includes(query));
      if (matchingEps.length > 0 || cat.toLowerCase().includes(query)) {
        filtered[cat] = matchingEps.length > 0 ? matchingEps : eps;
      }
    }
    return filtered;
  }, [categories, searchQuery]);

  // Sort data
  const sortedData = useMemo(() => {
    if (!data || !sortColumn) return data;
    return [...data].sort((a, b) => {
      const aVal = a[sortColumn];
      const bVal = b[sortColumn];
      if (aVal === bVal) return 0;
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;
      const comparison = aVal < bVal ? -1 : 1;
      return sortDirection === 'asc' ? comparison : -comparison;
    });
  }, [data, sortColumn, sortDirection]);

  // Get table columns
  const columns = useMemo(() => {
    if (!data || data.length === 0) return [];
    return Object.keys(data[0]);
  }, [data]);

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const downloadCSV = () => {
    if (!data || data.length === 0) return;

    const headers = columns.join(',');
    const rows = data.map(row =>
      columns.map(col => {
        const val = row[col];
        if (typeof val === 'string' && (val.includes(',') || val.includes('"'))) {
          return `"${val.replace(/"/g, '""')}"`;
        }
        return val;
      }).join(',')
    );

    const csv = [headers, ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `akshare_${selectedEndpoint}_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const formatValue = (value: any): string => {
    if (value === null || value === undefined) return '-';
    if (typeof value === 'number') {
      if (Math.abs(value) >= 1000000000) return `${(value / 1000000000).toFixed(2)}B`;
      if (Math.abs(value) >= 1000000) return `${(value / 1000000).toFixed(2)}M`;
      if (Math.abs(value) >= 1000) return `${(value / 1000).toFixed(2)}K`;
      return value.toLocaleString();
    }
    return String(value);
  };

  const getValueColor = (value: any, colName: string): string => {
    if (typeof value !== 'number') return FINCEPT.WHITE;

    // Check for percentage or change columns
    const lowerCol = colName.toLowerCase();
    if (lowerCol.includes('change') || lowerCol.includes('pct') || lowerCol.includes('涨跌')) {
      return value > 0 ? FINCEPT.GREEN : value < 0 ? FINCEPT.RED : FINCEPT.GRAY;
    }

    return FINCEPT.WHITE;
  };

  return (
    <div style={{
      height: '100%',
      backgroundColor: FINCEPT.DARK_BG,
      color: FINCEPT.WHITE,
      fontFamily: '"IBM Plex Mono", "Consolas", monospace',
      overflow: 'hidden',
      display: 'flex',
      flexDirection: 'column'
    }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&display=swap');

        *::-webkit-scrollbar { width: 6px; height: 6px; }
        *::-webkit-scrollbar-track { background: ${FINCEPT.DARK_BG}; }
        *::-webkit-scrollbar-thumb { background: ${FINCEPT.BORDER}; border-radius: 3px; }
        *::-webkit-scrollbar-thumb:hover { background: ${FINCEPT.MUTED}; }

        .terminal-glow { text-shadow: 0 0 10px ${FINCEPT.ORANGE}40; }
        .hover-row:hover { background-color: ${FINCEPT.HOVER} !important; }
      `}</style>

      {/* ========== TOP NAVIGATION BAR ========== */}
      <div style={{
        backgroundColor: FINCEPT.HEADER_BG,
        borderBottom: `2px solid ${FINCEPT.ORANGE}`,
        padding: '6px 12px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexShrink: 0,
        boxShadow: `0 2px 8px ${FINCEPT.ORANGE}20`
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Terminal Branding */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Globe size={18} color={FINCEPT.ORANGE} style={{ filter: 'drop-shadow(0 0 4px ' + FINCEPT.ORANGE + ')' }} />
            <span style={{
              color: FINCEPT.ORANGE,
              fontWeight: 700,
              fontSize: '14px',
              letterSpacing: '0.5px',
              textShadow: `0 0 10px ${FINCEPT.ORANGE}40`
            }}>
              {t('header.title')}
            </span>
          </div>

          <div style={{ height: '16px', width: '1px', backgroundColor: FINCEPT.BORDER }} />

          {/* Endpoint Count Badge */}
          <div style={{
            padding: '4px 10px',
            backgroundColor: `${FINCEPT.CYAN}20`,
            border: `1px solid ${FINCEPT.CYAN}`,
            borderRadius: '4px',
            fontSize: '10px',
            fontWeight: 700,
            color: FINCEPT.CYAN
          }}>
            {t('header.endpoints')}
          </div>

          <div style={{ height: '16px', width: '1px', backgroundColor: FINCEPT.BORDER }} />

          {/* Market Region Tabs */}
          <div style={{ display: 'flex', gap: '4px' }}>
            {MARKET_REGIONS.map(region => (
              <button
                key={region.id}
                onClick={() => setActiveRegion(region.id as MarketRegion)}
                style={{
                  padding: '4px 12px',
                  backgroundColor: activeRegion === region.id ? FINCEPT.ORANGE : 'transparent',
                  border: `1px solid ${activeRegion === region.id ? FINCEPT.ORANGE : FINCEPT.BORDER}`,
                  color: activeRegion === region.id ? FINCEPT.DARK_BG : FINCEPT.GRAY,
                  cursor: 'pointer',
                  fontSize: '10px',
                  fontWeight: 700,
                  transition: 'all 0.2s',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px'
                }}
              >
                <span>{region.flag}</span>
                <span>{region.name}</span>
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {/* Database Status */}
          {dbStatus.exists ? (
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '4px 8px',
              backgroundColor: `${FINCEPT.GREEN}20`,
              border: `1px solid ${FINCEPT.GREEN}`,
              borderRadius: '4px',
              fontSize: '9px',
              color: FINCEPT.GREEN
            }}>
              <Database size={10} />
              <span>{t('header.dbReady')}</span>
            </div>
          ) : (
            <button
              onClick={buildDatabase}
              disabled={loading}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '4px 10px',
                backgroundColor: FINCEPT.PURPLE,
                border: 'none',
                borderRadius: '4px',
                fontSize: '9px',
                fontWeight: 700,
                color: FINCEPT.WHITE,
                cursor: 'pointer',
                opacity: loading ? 0.5 : 1
              }}
            >
              <Database size={10} />
              {loading ? t('header.building') : t('header.buildDb')}
            </button>
          )}

          <div style={{ height: '16px', width: '1px', backgroundColor: FINCEPT.BORDER }} />

          {/* Clock */}
          <div style={{
            fontSize: '11px',
            fontWeight: 600,
            color: FINCEPT.CYAN,
            fontFamily: 'monospace'
          }}>
            {currentTime.toLocaleTimeString('en-US', { hour12: false })}
          </div>

          {/* Settings */}
          <button
            onClick={() => setShowSettings(!showSettings)}
            style={{
              padding: '4px 8px',
              backgroundColor: 'transparent',
              border: `1px solid ${FINCEPT.BORDER}`,
              color: FINCEPT.GRAY,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              transition: 'all 0.2s'
            }}
          >
            <Settings size={12} />
          </button>
        </div>
      </div>

      {/* ========== CATEGORY TABS BAR ========== */}
      <div style={{
        backgroundColor: FINCEPT.PANEL_BG,
        borderBottom: `1px solid ${FINCEPT.BORDER}`,
        padding: '8px 12px',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        overflowX: 'auto',
        flexShrink: 0
      }}>
        {STOCK_CATEGORIES.map(cat => {
          const Icon = cat.icon;
          const isActive = activeCategory.id === cat.id;

          return (
            <button
              key={cat.id}
              onClick={() => setActiveCategory(cat)}
              style={{
                padding: '8px 16px',
                backgroundColor: isActive ? `${cat.color}20` : 'transparent',
                border: `1px solid ${isActive ? cat.color : FINCEPT.BORDER}`,
                borderRadius: '4px',
                color: isActive ? cat.color : FINCEPT.GRAY,
                cursor: 'pointer',
                fontSize: '10px',
                fontWeight: 700,
                transition: 'all 0.2s',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                whiteSpace: 'nowrap'
              }}
            >
              <Icon size={14} />
              <span>{cat.name}</span>
            </button>
          );
        })}
      </div>

      {/* ========== MAIN CONTENT AREA ========== */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* LEFT SIDEBAR - Endpoints Browser */}
        <div style={{
          width: '300px',
          minWidth: '300px',
          backgroundColor: FINCEPT.PANEL_BG,
          borderRight: `1px solid ${FINCEPT.BORDER}`,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          flexShrink: 0
        }}>
          {/* Category Header */}
          <div style={{
            padding: '12px',
            backgroundColor: FINCEPT.HEADER_BG,
            borderBottom: `1px solid ${FINCEPT.BORDER}`
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
              {React.createElement(activeCategory.icon, { size: 16, color: activeCategory.color })}
              <span style={{ fontSize: '12px', fontWeight: 700, color: activeCategory.color }}>
                {activeCategory.name}
              </span>
              <span style={{ fontSize: '10px', color: FINCEPT.MUTED, marginLeft: 'auto' }}>
                {endpoints.length} {t('sidebar.endpoints')}
              </span>
            </div>
            <div style={{ fontSize: '10px', color: FINCEPT.GRAY }}>
              {activeCategory.description}
            </div>
          </div>

          {/* Search */}
          <div style={{ padding: '8px 12px', borderBottom: `1px solid ${FINCEPT.BORDER}` }}>
            <div style={{ position: 'relative' }}>
              <Search size={14} style={{
                position: 'absolute',
                left: '10px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: FINCEPT.MUTED
              }} />
              <input
                type="text"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder={t('sidebar.searchPlaceholder')}
                style={{
                  width: '100%',
                  padding: '8px 32px 8px 32px',
                  backgroundColor: FINCEPT.DARK_BG,
                  border: `1px solid ${FINCEPT.BORDER}`,
                  borderRadius: '4px',
                  color: FINCEPT.WHITE,
                  fontSize: '11px'
                }}
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  style={{
                    position: 'absolute',
                    right: '8px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    padding: '2px'
                  }}
                >
                  <X size={12} color={FINCEPT.MUTED} />
                </button>
              )}
            </div>
          </div>

          {/* Symbol Input */}
          <div style={{ padding: '8px 12px', borderBottom: `1px solid ${FINCEPT.BORDER}` }}>
            <div style={{ fontSize: '9px', color: FINCEPT.GRAY, marginBottom: '4px', fontWeight: 700 }}>
              {t('sidebar.symbolLabel')}
            </div>
            <input
              type="text"
              value={symbolInput}
              onChange={e => setSymbolInput(e.target.value.toUpperCase())}
              placeholder={t('sidebar.symbolPlaceholder')}
              style={{
                width: '100%',
                padding: '8px 12px',
                backgroundColor: FINCEPT.DARK_BG,
                border: `1px solid ${FINCEPT.BORDER}`,
                borderRadius: '4px',
                color: FINCEPT.YELLOW,
                fontSize: '12px',
                fontWeight: 700,
                fontFamily: 'monospace'
              }}
            />
          </div>

          {/* Endpoints List */}
          <div style={{ flex: 1, overflow: 'auto' }}>
            {loadingEndpoints ? (
              <div style={{ padding: '40px', textAlign: 'center' }}>
                <RefreshCw size={24} className="animate-spin" style={{ color: FINCEPT.ORANGE, margin: '0 auto 12px' }} />
                <div style={{ fontSize: '11px', color: FINCEPT.GRAY }}>{t('sidebar.loadingEndpoints')}</div>
              </div>
            ) : Object.keys(filteredCategories).length > 0 ? (
              Object.entries(filteredCategories).map(([category, categoryEndpoints]) => (
                <div key={category}>
                  <button
                    onClick={() => toggleCategory(category)}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      backgroundColor: FINCEPT.HEADER_BG,
                      border: 'none',
                      borderBottom: `1px solid ${FINCEPT.BORDER}`,
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      cursor: 'pointer',
                      textAlign: 'left'
                    }}
                  >
                    {expandedCategories.has(category) ? (
                      <ChevronDown size={12} color={FINCEPT.ORANGE} />
                    ) : (
                      <ChevronRight size={12} color={FINCEPT.MUTED} />
                    )}
                    <span style={{ fontSize: '10px', fontWeight: 700, color: FINCEPT.ORANGE }}>
                      {category}
                    </span>
                    <span style={{ fontSize: '9px', color: FINCEPT.MUTED, marginLeft: 'auto' }}>
                      {categoryEndpoints.length}
                    </span>
                  </button>

                  {expandedCategories.has(category) && (
                    <div>
                      {categoryEndpoints.map(endpoint => {
                        const isActive = selectedEndpoint === endpoint;
                        const isFav = isFavorite(activeCategory.script, endpoint);

                        return (
                          <div
                            key={endpoint}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              padding: '2px 8px',
                              borderBottom: `1px solid ${FINCEPT.BORDER}40`
                            }}
                          >
                            <button
                              onClick={() => executeQuery(activeCategory.script, endpoint, symbolInput || undefined)}
                              style={{
                                flex: 1,
                                padding: '8px 12px',
                                backgroundColor: isActive ? `${activeCategory.color}15` : 'transparent',
                                border: 'none',
                                borderLeft: isActive ? `2px solid ${activeCategory.color}` : '2px solid transparent',
                                color: isActive ? activeCategory.color : FINCEPT.WHITE,
                                cursor: 'pointer',
                                fontSize: '10px',
                                textAlign: 'left',
                                fontFamily: 'monospace',
                                transition: 'all 0.15s'
                              }}
                              className="hover-row"
                            >
                              {endpoint}
                            </button>
                            <button
                              onClick={() => toggleFavorite(activeCategory.script, endpoint)}
                              style={{
                                padding: '4px',
                                background: 'none',
                                border: 'none',
                                cursor: 'pointer'
                              }}
                            >
                              {isFav ? (
                                <BookmarkCheck size={12} color={FINCEPT.YELLOW} />
                              ) : (
                                <Bookmark size={12} color={FINCEPT.MUTED} />
                              )}
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              ))
            ) : (
              <div style={{ padding: '20px', textAlign: 'center', color: FINCEPT.MUTED, fontSize: '11px' }}>
                {t('sidebar.noEndpoints')}
              </div>
            )}
          </div>
        </div>

        {/* CENTER - Data Display Area */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', minWidth: 0 }}>
          {/* Toolbar */}
          <div style={{
            padding: '8px 12px',
            backgroundColor: FINCEPT.HEADER_BG,
            borderBottom: `1px solid ${FINCEPT.BORDER}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexShrink: 0
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              {selectedEndpoint && (
                <>
                  <span style={{ fontSize: '12px', fontWeight: 700, color: activeCategory.color, fontFamily: 'monospace' }}>
                    {selectedEndpoint}
                  </span>
                  {responseInfo && (
                    <span style={{ fontSize: '10px', color: FINCEPT.MUTED }}>
                      {responseInfo.count.toLocaleString()} {t('toolbar.records')}
                    </span>
                  )}
                </>
              )}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              {/* View Mode Toggle */}
              <div style={{ display: 'flex', border: `1px solid ${FINCEPT.BORDER}`, borderRadius: '4px', overflow: 'hidden' }}>
                <button
                  onClick={() => setViewMode('table')}
                  style={{
                    padding: '4px 10px',
                    backgroundColor: viewMode === 'table' ? FINCEPT.HOVER : 'transparent',
                    border: 'none',
                    color: viewMode === 'table' ? FINCEPT.WHITE : FINCEPT.MUTED,
                    cursor: 'pointer',
                    fontSize: '10px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}
                >
                  <Table size={12} />
                  {t('toolbar.table')}
                </button>
                <button
                  onClick={() => setViewMode('json')}
                  style={{
                    padding: '4px 10px',
                    backgroundColor: viewMode === 'json' ? FINCEPT.HOVER : 'transparent',
                    border: 'none',
                    color: viewMode === 'json' ? FINCEPT.WHITE : FINCEPT.MUTED,
                    cursor: 'pointer',
                    fontSize: '10px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}
                >
                  <Code size={12} />
                  {t('toolbar.json')}
                </button>
              </div>

              {data && (
                <>
                  <button
                    onClick={downloadCSV}
                    style={{
                      padding: '4px 8px',
                      backgroundColor: 'transparent',
                      border: `1px solid ${FINCEPT.BORDER}`,
                      borderRadius: '4px',
                      color: FINCEPT.GRAY,
                      cursor: 'pointer'
                    }}
                    title={t('toolbar.downloadCsv')}
                  >
                    <Download size={12} />
                  </button>
                  <button
                    onClick={() => copyToClipboard(JSON.stringify(data, null, 2))}
                    style={{
                      padding: '4px 8px',
                      backgroundColor: 'transparent',
                      border: `1px solid ${FINCEPT.BORDER}`,
                      borderRadius: '4px',
                      color: FINCEPT.GRAY,
                      cursor: 'pointer'
                    }}
                    title={t('toolbar.copyJson')}
                  >
                    <Copy size={12} />
                  </button>
                </>
              )}

              {selectedEndpoint && (
                <button
                  onClick={() => executeQuery(activeCategory.script, selectedEndpoint, symbolInput || undefined)}
                  disabled={loading}
                  style={{
                    padding: '6px 12px',
                    backgroundColor: FINCEPT.ORANGE,
                    border: 'none',
                    borderRadius: '4px',
                    color: FINCEPT.DARK_BG,
                    cursor: 'pointer',
                    fontSize: '10px',
                    fontWeight: 700,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
                  {t('toolbar.refresh')}
                </button>
              )}
            </div>
          </div>

          {/* Data Content */}
          <div style={{ flex: 1, overflow: 'auto', padding: '0' }}>
            {loading ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '16px' }}>
                <RefreshCw size={40} className="animate-spin" style={{ color: FINCEPT.ORANGE }} />
                <div style={{ fontSize: '12px', color: FINCEPT.GRAY }}>{t('dataDisplay.loading')}</div>
              </div>
            ) : error ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '16px', padding: '40px' }}>
                <AlertCircle size={40} color={FINCEPT.RED} />
                <div style={{ fontSize: '14px', fontWeight: 600, color: FINCEPT.WHITE }}>{t('dataDisplay.queryFailed')}</div>
                <div style={{
                  padding: '12px 16px',
                  backgroundColor: `${FINCEPT.RED}20`,
                  border: `1px solid ${FINCEPT.RED}`,
                  borderRadius: '4px',
                  fontSize: '11px',
                  color: FINCEPT.RED,
                  fontFamily: 'monospace',
                  maxWidth: '500px',
                  textAlign: 'center'
                }}>
                  {error}
                </div>
              </div>
            ) : data && data.length > 0 ? (
              viewMode === 'table' ? (
                <div style={{ overflow: 'auto', height: '100%' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '11px' }}>
                    <thead>
                      <tr style={{ backgroundColor: FINCEPT.HEADER_BG, position: 'sticky', top: 0, zIndex: 10 }}>
                        {columns.map(col => (
                          <th
                            key={col}
                            onClick={() => {
                              if (sortColumn === col) {
                                setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
                              } else {
                                setSortColumn(col);
                                setSortDirection('asc');
                              }
                            }}
                            style={{
                              padding: '10px 12px',
                              textAlign: 'left',
                              color: FINCEPT.ORANGE,
                              fontWeight: 700,
                              borderBottom: `2px solid ${FINCEPT.ORANGE}`,
                              cursor: 'pointer',
                              whiteSpace: 'nowrap',
                              fontSize: '10px'
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                              <span style={{ maxWidth: '150px', overflow: 'hidden', textOverflow: 'ellipsis' }} title={col}>
                                {col}
                              </span>
                              {sortColumn === col && (
                                <ArrowUpDown size={10} color={FINCEPT.CYAN} />
                              )}
                            </div>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {(sortedData || data).slice(0, 500).map((row, idx) => (
                        <tr
                          key={idx}
                          className="hover-row"
                          style={{
                            backgroundColor: idx % 2 === 0 ? FINCEPT.PANEL_BG : FINCEPT.DARK_BG,
                            borderBottom: `1px solid ${FINCEPT.BORDER}`
                          }}
                        >
                          {columns.map(col => {
                            const value = row[col];
                            const color = getValueColor(value, col);

                            return (
                              <td
                                key={col}
                                style={{
                                  padding: '8px 12px',
                                  color,
                                  fontFamily: typeof value === 'number' ? 'monospace' : 'inherit',
                                  whiteSpace: 'nowrap',
                                  maxWidth: '200px',
                                  overflow: 'hidden',
                                  textOverflow: 'ellipsis'
                                }}
                                title={String(value)}
                              >
                                {formatValue(value)}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {data.length > 500 && (
                    <div style={{ textAlign: 'center', padding: '16px', color: FINCEPT.MUTED, fontSize: '11px' }}>
                      {t('dataDisplay.showingRecords', { showing: 500, total: data.length.toLocaleString() })}
                    </div>
                  )}
                </div>
              ) : (
                <pre style={{
                  padding: '16px',
                  backgroundColor: FINCEPT.HEADER_BG,
                  color: FINCEPT.WHITE,
                  fontSize: '10px',
                  fontFamily: 'monospace',
                  overflow: 'auto',
                  height: '100%',
                  margin: 0
                }}>
                  {JSON.stringify(data.slice(0, 100), null, 2)}
                  {data.length > 100 && `\n\n${t('dataDisplay.moreRecords', { count: data.length - 100 })}`}
                </pre>
              )
            ) : !selectedEndpoint ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '20px', padding: '40px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <Globe size={48} color={FINCEPT.ORANGE} />
                </div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: FINCEPT.WHITE }}>
                  {t('dataDisplay.welcomeTitle')}
                </div>
                <div style={{ fontSize: '12px', color: FINCEPT.GRAY, textAlign: 'center', maxWidth: '500px' }}>
                  {t('dataDisplay.welcomeDescription')}
                </div>

                {/* Quick Stats */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginTop: '20px' }}>
                  {STOCK_CATEGORIES.slice(0, 4).map(cat => {
                    const Icon = cat.icon;
                    return (
                      <button
                        key={cat.id}
                        onClick={() => setActiveCategory(cat)}
                        style={{
                          padding: '16px',
                          backgroundColor: FINCEPT.PANEL_BG,
                          border: `1px solid ${FINCEPT.BORDER}`,
                          borderRadius: '8px',
                          cursor: 'pointer',
                          textAlign: 'center',
                          transition: 'all 0.2s'
                        }}
                      >
                        <Icon size={24} color={cat.color} style={{ marginBottom: '8px' }} />
                        <div style={{ fontSize: '11px', fontWeight: 700, color: cat.color }}>{cat.name}</div>
                        <div style={{ fontSize: '9px', color: FINCEPT.MUTED, marginTop: '4px' }}>{cat.description}</div>
                      </button>
                    );
                  })}
                </div>
              </div>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: FINCEPT.MUTED }}>
                {t('dataDisplay.noData')}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT SIDEBAR - History & Favorites */}
        <div style={{
          width: '250px',
          minWidth: '250px',
          backgroundColor: FINCEPT.PANEL_BG,
          borderLeft: `1px solid ${FINCEPT.BORDER}`,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          flexShrink: 0
        }}>
          {/* Tabs */}
          <div style={{
            display: 'flex',
            backgroundColor: FINCEPT.HEADER_BG,
            borderBottom: `1px solid ${FINCEPT.BORDER}`
          }}>
            {[
              { id: 'favorites', label: t('rightPanel.favorites'), icon: BookmarkCheck, count: favorites.length },
              { id: 'history', label: t('rightPanel.history'), icon: History, count: queryHistory.length }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveBottomTab(tab.id as BottomPanelTab)}
                style={{
                  flex: 1,
                  padding: '10px 8px',
                  backgroundColor: activeBottomTab === tab.id ? FINCEPT.HOVER : 'transparent',
                  border: 'none',
                  borderBottom: activeBottomTab === tab.id ? `2px solid ${FINCEPT.ORANGE}` : '2px solid transparent',
                  color: activeBottomTab === tab.id ? FINCEPT.ORANGE : FINCEPT.GRAY,
                  cursor: 'pointer',
                  fontSize: '9px',
                  fontWeight: 700,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '4px'
                }}
              >
                <tab.icon size={10} />
                {tab.label} ({tab.count})
              </button>
            ))}
          </div>

          {/* Content */}
          <div style={{ flex: 1, overflow: 'auto' }}>
            {activeBottomTab === 'favorites' && (
              favorites.length === 0 ? (
                <div style={{ padding: '20px', textAlign: 'center', color: FINCEPT.MUTED, fontSize: '11px' }}>
                  {t('rightPanel.noFavorites')}
                </div>
              ) : (
                favorites.map((fav, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      const cat = STOCK_CATEGORIES.find(c => c.script === fav.script);
                      if (cat) {
                        setActiveCategory(cat);
                        executeQuery(fav.script, fav.endpoint, symbolInput || undefined);
                      }
                    }}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      backgroundColor: 'transparent',
                      border: 'none',
                      borderBottom: `1px solid ${FINCEPT.BORDER}`,
                      textAlign: 'left',
                      cursor: 'pointer'
                    }}
                    className="hover-row"
                  >
                    <div style={{ fontSize: '10px', color: FINCEPT.WHITE, fontFamily: 'monospace' }}>{fav.endpoint}</div>
                    <div style={{ fontSize: '9px', color: FINCEPT.MUTED, marginTop: '2px' }}>
                      {fav.script.replace('akshare_stocks_', '').replace('.py', '')}
                    </div>
                  </button>
                ))
              )
            )}

            {activeBottomTab === 'history' && (
              queryHistory.length === 0 ? (
                <div style={{ padding: '20px', textAlign: 'center', color: FINCEPT.MUTED, fontSize: '11px' }}>
                  {t('rightPanel.noHistory')}
                </div>
              ) : (
                queryHistory.map((item) => (
                  <button
                    key={item.id}
                    onClick={() => {
                      const cat = STOCK_CATEGORIES.find(c => c.script === item.script);
                      if (cat) {
                        setActiveCategory(cat);
                        executeQuery(item.script, item.endpoint, symbolInput || undefined);
                      }
                    }}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      backgroundColor: 'transparent',
                      border: 'none',
                      borderBottom: `1px solid ${FINCEPT.BORDER}`,
                      textAlign: 'left',
                      cursor: 'pointer'
                    }}
                    className="hover-row"
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      {item.success ? (
                        <div style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: FINCEPT.GREEN }} />
                      ) : (
                        <div style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: FINCEPT.RED }} />
                      )}
                      <span style={{ fontSize: '10px', color: FINCEPT.WHITE, fontFamily: 'monospace' }}>{item.endpoint}</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '4px' }}>
                      <span style={{ fontSize: '9px', color: FINCEPT.MUTED }}>
                        {new Date(item.timestamp).toLocaleTimeString()}
                      </span>
                      {item.count !== undefined && (
                        <span style={{ fontSize: '9px', color: FINCEPT.CYAN }}>{item.count} {t('rightPanel.rows')}</span>
                      )}
                    </div>
                  </button>
                ))
              )
            )}
          </div>

          {/* Quick Stats */}
          <div style={{
            padding: '12px',
            backgroundColor: FINCEPT.HEADER_BG,
            borderTop: `1px solid ${FINCEPT.BORDER}`,
            flexShrink: 0
          }}>
            <div style={{ fontSize: '9px', color: FINCEPT.GRAY, marginBottom: '8px', fontWeight: 700 }}>
              {t('quickStats.title')}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
              <div style={{
                padding: '8px',
                backgroundColor: FINCEPT.PANEL_BG,
                border: `1px solid ${FINCEPT.BORDER}`,
                borderRadius: '4px'
              }}>
                <div style={{ fontSize: '16px', fontWeight: 700, color: FINCEPT.CYAN }}>398</div>
                <div style={{ fontSize: '8px', color: FINCEPT.MUTED }}>{t('quickStats.endpoints')}</div>
              </div>
              <div style={{
                padding: '8px',
                backgroundColor: FINCEPT.PANEL_BG,
                border: `1px solid ${FINCEPT.BORDER}`,
                borderRadius: '4px'
              }}>
                <div style={{ fontSize: '16px', fontWeight: 700, color: FINCEPT.ORANGE }}>8</div>
                <div style={{ fontSize: '8px', color: FINCEPT.MUTED }}>{t('quickStats.categories')}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ========== STATUS BAR ========== */}
      <div style={{
        borderTop: `1px solid ${FINCEPT.BORDER}`,
        backgroundColor: FINCEPT.HEADER_BG,
        padding: '4px 12px',
        fontSize: '9px',
        color: FINCEPT.GRAY,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexShrink: 0
      }}>
        <span>
          {t('statusBar.version', { version: APP_VERSION })} | {t('statusBar.platform')} | 398+ {t('quickStats.endpoints')}
        </span>
        <span>
          {t('statusBar.category')}: <span style={{ color: activeCategory.color }}>{activeCategory.name}</span> |
          {t('statusBar.region')}: <span style={{ color: FINCEPT.ORANGE }}>{MARKET_REGIONS.find(r => r.id === activeRegion)?.name}</span> |
          {t('statusBar.db')}: <span style={{ color: dbStatus.exists ? FINCEPT.GREEN : FINCEPT.RED }}>
            {dbStatus.exists ? t('statusBar.ready') : t('statusBar.notBuilt')}
          </span>
        </span>
      </div>
    </div>
  );
};

export default AsiaMarketsTab;
