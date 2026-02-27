// FinceptTerminal Professional News RSS Feed Service
// Fetches real-time news from 20+ financial RSS feeds
// NOW POWERED BY RUST BACKEND - 95% faster than JavaScript implementation
// With intelligent caching that invalidates when feeds are updated

import { invoke } from '@tauri-apps/api/core';
import { Command } from '@tauri-apps/plugin-shell'; // <--- 新增这一行
import { cacheService, TTL } from '../cache/cacheService';

export interface NewsArticle {
  id: string;
  time: string;
  priority: 'FLASH' | 'URGENT' | 'BREAKING' | 'ROUTINE';
  category: string;
  headline: string;
  summary: string;
  // --- 新增下面这两个字段 ---
  headline_zh?: string; // 中文标题
  summary_zh?: string;  // 中文摘要

  source: string;
  region: string;
  sentiment: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
  impact: 'HIGH' | 'MEDIUM' | 'LOW';
  tickers: string[];
  classification: string;
  link?: string;
  pubDate?: Date;
}

// ============================================================================
// Cache Keys & Configuration
// ============================================================================

const NEWS_CACHE_KEY = 'news:articles:all';
const NEWS_SOURCES_CACHE_KEY = 'news:sources:active';
const NEWS_FEED_COUNT_CACHE_KEY = 'news:feeds:count';
const NEWS_CACHE_CATEGORY = 'news';

// Default TTL - 10 minutes (will be overridden by user's refresh interval)
let currentCacheTTL = TTL['10m'];

// Cache version to invalidate when feeds are updated
let cacheVersion = 0;

/**
 * Set the cache TTL based on user's refresh interval
 * Called when user changes refresh interval in NewsTab
 */
export function setNewsCacheTTL(minutes: number): void {
  currentCacheTTL = minutes * 60;
  console.log(`[NewsService] Cache TTL set to ${minutes} minutes`);
}

/**
 * Invalidate all news cache - call this when RSS feeds are updated
 */
export async function invalidateNewsCache(): Promise<void> {
  cacheVersion++;
  try {
    await cacheService.invalidateCategory(NEWS_CACHE_CATEGORY);
    console.log('[NewsService] News cache invalidated');
  } catch (error) {
    console.error('[NewsService] Failed to invalidate cache:', error);
  }
}

/**
 * Get cache key with version for automatic invalidation
 */
function getVersionedCacheKey(baseKey: string): string {
  return `${baseKey}:v${cacheVersion}`;
}

// ============================================================================
// Fetch Functions with Caching
// ============================================================================

/**
 * Fetch all RSS feeds using Rust backend with caching
 * @param forceRefresh - If true, bypass cache and fetch fresh data
 */
export async function fetchAllNews(forceRefresh: boolean = false): Promise<NewsArticle[]> {
  const cacheKey = getVersionedCacheKey(NEWS_CACHE_KEY);

  // Check cache first (unless force refresh)
  if (!forceRefresh) {
    try {
      const cached = await cacheService.get<NewsArticle[]>(cacheKey);
      if (cached && !cached.isStale) {
        console.log(`[NewsService] Returning ${cached.data.length} cached articles`);
        return cached.data;
      }
    } catch (error) {
      console.warn('[NewsService] Cache read failed:', error);
    }
  }

  // Fetch fresh data from Rust backend
  try {
    const articles = await invoke<NewsArticle[]>('fetch_all_rss_news');

    // Cache the results
    try {
      await cacheService.set(cacheKey, articles, NEWS_CACHE_CATEGORY, currentCacheTTL);
      console.log(`[NewsService] Cached ${articles.length} articles (TTL: ${currentCacheTTL}s)`);
    } catch (cacheError) {
      console.warn('[NewsService] Failed to cache articles:', cacheError);
    }

    return articles;
  } catch (error) {
    console.error('[NewsService] Rust backend fetch failed:', error);

    // Try to return stale cache data as fallback
    try {
      const stale = await cacheService.getWithStale<NewsArticle[]>(cacheKey);
      if (stale) {
        console.log('[NewsService] Returning stale cached data as fallback');
        return stale.data;
      }
    } catch {
      // Ignore stale cache errors
    }

    return [];
  }
}

/**
 * Get RSS feed count with caching
 */
export async function getRSSFeedCount(): Promise<number> {
  const cacheKey = getVersionedCacheKey(NEWS_FEED_COUNT_CACHE_KEY);

  try {
    const cached = await cacheService.get<number>(cacheKey);
    if (cached && !cached.isStale) {
      return cached.data;
    }
  } catch {
    // Ignore cache errors
  }

  try {
    const count = await invoke<number>('get_rss_feed_count');

    // Cache for longer - feed count doesn't change often
    await cacheService.set(cacheKey, count, NEWS_CACHE_CATEGORY, TTL['1h']);

    return count;
  } catch (error) {
    return 9;
  }
}

/**
 * Get active sources with caching
 */
export async function getActiveSources(): Promise<string[]> {
  const cacheKey = getVersionedCacheKey(NEWS_SOURCES_CACHE_KEY);

  try {
    const cached = await cacheService.get<string[]>(cacheKey);
    if (cached && !cached.isStale) {
      return cached.data;
    }
  } catch {
    // Ignore cache errors
  }

  try {
    const sources = await invoke<string[]>('get_active_sources');

    // Cache for longer - sources list doesn't change often
    await cacheService.set(cacheKey, sources, NEWS_CACHE_CATEGORY, TTL['1h']);

    return sources;
  } catch (error) {
    return ['YAHOO', 'INVESTING.COM', 'COINDESK', 'COINTELEGRAPH', 'DECRYPT', 'TECHCRUNCH', 'THE VERGE', 'ARS TECHNICA', 'OILPRICE'];
  }
}

/**
 * Check if using mock data (always false - we use real Rust backend)
 * @deprecated Kept for backward compatibility
 */
export function isUsingMockData(): boolean {
  return false;
}

// ============================================================================
// Cache Utilities for NewsTab
// ============================================================================

/**
 * Get cache statistics for news data
 */
export async function getNewsCacheStats(): Promise<{
  hasCachedData: boolean;
  articleCount: number;
  cacheAge: number | null;
}> {
  try {
    const cacheKey = getVersionedCacheKey(NEWS_CACHE_KEY);
    const cached = await cacheService.getWithStale<NewsArticle[]>(cacheKey);

    if (cached) {
      return {
        hasCachedData: true,
        articleCount: cached.data.length,
        cacheAge: cached.isStale ? -1 : 0, // -1 means stale
      };
    }
  } catch {
    // Ignore errors
  }

  return {
    hasCachedData: false,
    articleCount: 0,
    cacheAge: null,
  };
}

/**
 * 调用本地 Python 脚本翻译新闻列表
 */
async function translateBatch(articles: NewsArticle[]): Promise<NewsArticle[]> {
  if (!articles || articles.length === 0) return [];

  try {
    console.log(`[NewsService] 开始翻译 ${articles.length} 条新闻...`);

    // 创建命令，调用我们在 resources 目录下的脚本
    // 注意：这里假设您的 Tauri 配置允许运行 python
    // 如果是开发环境，可能需要用绝对路径或者直接用 'python' 命令
    const command = Command.sidecar('bin/python/runtime', [
      'resources/scripts/translate_text.py'
    ]);

    // 备选方案：如果您没有配置 sidecar，可以尝试直接调用 python
    // const command = Command.create('python', ['resources/scripts/translate_text.py']);

    const child = await command.spawn();

    // 将新闻数据作为 JSON 字符串写入标准输入 (stdin)
    const writer = child.stdin.getWriter();
    await writer.write(JSON.stringify(articles));
    await writer.close();

    // 读取脚本的标准输出 (stdout)
    let output = '';
    const reader = child.stdout.getReader();

    try {
      while (true) {
        const {done, value} = await reader.read();
        if (done) break;
        // TextDecoder 将 Uint8Array 转换为字符串
        output += new TextDecoder().decode(value);
      }
    } finally {
      reader.releaseLock();
    }

    // 解析返回的 JSON
    if (!output) {
      console.warn('[NewsService] 翻译脚本没有返回数据');
      return articles;
    }

    const translatedArticles = JSON.parse(output);
    console.log('[NewsService] 翻译完成');

    // 将 Python 返回的字段 (title_zh, description_zh) 映射回我们的接口 (headline_zh, summary_zh)
    return translatedArticles.map((item: any) => ({
      ...item,
      headline_zh: item.title_zh,     // 映射 Python 脚本返回的字段
      summary_zh: item.description_zh // 映射 Python 脚本返回的字段
    }));

  } catch (error) {
    console.error('[NewsService] 翻译失败，将显示原文:', error);
    // 发生错误时，返回原始数据，不影响用户使用
    return articles;
  }
}