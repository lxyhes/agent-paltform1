// File: src/i18n/config.ts
// i18next configuration for internationalization

import i18next from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import Backend from 'i18next-http-backend';
import { invoke } from '@tauri-apps/api/core';

// Custom storage backend using SQLite
const sqliteStorage = {
  name: 'sqliteStorage',
  async: true,

  // Async read
  read: async (language: string, namespace: string, callback: (error: any, data: any) => void) => {
    // Not used by i18next-browser-languagedetector
    callback(null, null);
  },

  // Async write
  save: async (language: string, namespace: string, data: any) => {
    // Not used by i18next-browser-languagedetector
  }
};

// Custom language detector using SQLite
const sqliteLanguageDetector = {
  name: 'sqliteDetector',
  lookup: async (): Promise<string | undefined> => {
    try {
      const lang = await invoke<string>('storage_get_optional', { key: 'i18nextLng' });
      return lang || undefined;
    } catch (error) {
      console.error('[i18n] Failed to get language from SQLite:', error);
      return undefined;
    }
  },
  cacheUserLanguage: async (lng: string) => {
    try {
      await invoke('storage_set', { key: 'i18nextLng', value: lng });
    } catch (error) {
      console.error('[i18n] Failed to save language to SQLite:', error);
    }
  }
};

i18next
  .use(Backend) // Load translations from public folder
  .use(LanguageDetector) // Auto-detect user language
  .use(initReactI18next) // Pass i18n to react-i18next
  .init({
    lng: 'zh',
    fallbackLng: 'en',
    preload: ['zh', 'en'],
    ns: ['common', 'settings', 'dashboard'],
    defaultNS: 'common',
    supportedLngs: ['en', 'es', 'fr', 'de', 'zh', 'ja', 'hi', 'ar', 'pt', 'ru', 'bn', 'ko', 'tr', 'it', 'id', 'vi', 'th', 'pl', 'uk', 'ro'],

    backend: {
      loadPath: '/locales/{{lng}}/{{ns}}.json',
    },

    detection: {
      order: ['sqliteDetector','querystring', 'cookie', 'navigator'],
      caches: [], // Disabled - using SQLite for persistence
    },

    interpolation: {
      escapeValue: false, // React already escapes
    },
// 👇 关键修改 2：加入全局防乱码拦截器 👇
    parseMissingKeyHandler: (key: string) => {
      // 当系统遇到翻译失败的 key，且包含 widgets. 前缀时触发拦截
      if (key && key.startsWith('widgets.')) {
        // 将类似 widgets.index.S&P 500 切割，只取最后一段 S&P 500 或者 portfolio
        const parts = key.split('.');
        const rawName = parts[parts.length - 1];

        // 自动将各种小组件的英文代号映射为优美的中文标题
        const cnMap: Record<string, string> = {
          "globalIndices": "全球指数",
          "news": "实时资讯",
          "market": "市场数据",
          "watchlist": "自选列表",
          "forum": "社区动态",
          "crypto": "加密货币",
          "commodities": "大宗商品",
          "indices": "全球指数",
          "forex": "外汇市场",
          "maritime": "海事追踪",
          "datasource": "数据源连接",
          "polymarket": "预测市场",
          "economic": "经济指标",
          "portfolio": "投资组合摘要",
          "alerts": "价格预警",
          "calendar": "经济日历",
          "quicktrade": "快捷交易面板",
          "geopolitics": "地缘政治监控",
          "performance": "交易表现统计",
          "world_monitor": "全球情报雷达",
          "quantplatform": "量化引擎"
        };

        // 如果是标题就返回中文，如果是股票/外汇标的（如 S&P 500, EUR/USD）就返回纯净的代码本身
        return cnMap[rawName] || rawName;
      }
      return key; // 其他内容保持原样
    },

    defaultNS: 'common',
    ns: [
      'common', 'auth', 'dashboard', 'settings', 'tabs',
      'chat', 'economics', 'equityResearch', 'forum', 'geopolitics',
      'loginAudit', 'maritime', 'markets', 'news', 'portfolio',
      'profile', 'screener', 'trading', 'watchlist', 'dataMapping',
      'dataSources', 'docs', 'notes', 'support', 'nodeEditor',
      'reportBuilder', 'alphaArena', 'codeEditor', 'agentConfig',
      'dbnomics', 'excel', 'marketplace', 'backtesting', 'akshare',
      'menu', 'aiQuantLab'
    ],

    react: {
      useSuspense: false, // Prevent suspense issues with Tauri
    },
  });

// Load saved language from SQLite on init
(async () => {
  try {
    const savedLang = await invoke<string>('storage_get_optional', { key: 'i18nextLng' });
    const supportedLngs = i18next.options.supportedLngs;
    if (savedLang && Array.isArray(supportedLngs) && supportedLngs.includes(savedLang)) {
      await i18next.changeLanguage(savedLang);
    }
  } catch (error) {
    console.error('[i18n] Failed to load saved language:', error);
  }
})();

// Save language to SQLite on change
i18next.on('languageChanged', async (lng) => {
  try {
    await invoke('storage_set', { key: 'i18nextLng', value: lng });
  } catch (error) {
    console.error('[i18n] Failed to save language:', error);
  }
});

// Debug: Log failed namespace loads
i18next.on('failedLoading', (lng, ns, msg) => {
  console.error(`[i18n] Failed loading ${ns} for ${lng}:`, msg);
});

// Debug: Log missing keys
i18next.on('missingKey', (lng, ns, key, fallbackValue) => {
  console.warn(`[i18n] Missing key: ${ns}:${key} (${lng})`);
});

export default i18next;
