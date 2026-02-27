/**
 * Proxy Fetch Adapter for CCXT
 *
 * Custom fetch implementation that routes requests through Rust backend
 * to enable system proxy support in Tauri WebView environment
 */

import { proxyRequest } from '@/services/networkProxyService';

/**
 * Create a custom fetch function that routes through Rust backend
 */
export function createProxyFetch(exchange: any, customProxy?: string) {
  return async (
    url: string,
    options: RequestInit = {}
  ): Promise<Response> => {
    try {
      const method = (options.method || 'GET') as 'GET' | 'POST' | 'PUT' | 'DELETE' | 'HEAD';
      const headers = options.headers as Record<string, string> | undefined;
      const body = options.body as string | undefined;
      const timeoutMs = 30000; // 30 seconds default timeout

      // Get base URL from exchange configuration
      let baseUrl: string | undefined = undefined;
      const urlsObj = exchange.urls;

      console.log('[ProxyFetch] Exchange URLs:', JSON.stringify(urlsObj));

      if (urlsObj) {
        // Check for api.public or api.private (Kraken uses this structure)
        if (urlsObj.api && typeof urlsObj.api === 'object') {
          baseUrl = urlsObj.api.public || urlsObj.api.private;
          console.log('[ProxyFetch] Found baseUrl from urls.api.public/private:', baseUrl);
        }
        // Fallback: Check for api.rest, api, or rest keys
        else if (urlsObj.api && typeof urlsObj.api === 'string') {
          baseUrl = urlsObj.api;
          console.log('[ProxyFetch] Found baseUrl from urls.api:', baseUrl);
        } else if (urlsObj.rest && typeof urlsObj.rest === 'string') {
          baseUrl = urlsObj.rest;
          console.log('[ProxyFetch] Found baseUrl from urls.rest:', baseUrl);
        }
      }

      // For Kraken, we need to add /0/public/ to the URL if it's not already there
      // This is because CCXT expects the base URL to include the full API path
      let effectiveUrl = url;
      if (exchange.id === 'kraken' && !url.startsWith('http')) {
        // Check if the URL already has the correct path
        if (!url.startsWith('0/public/') && !url.startsWith('0/private/')) {
          effectiveUrl = `0/public/${url}`;
          console.log('[ProxyFetch] Adjusted Kraken URL:', url, '->', effectiveUrl);
        }
      }

      console.log(`[ProxyFetch] ${method} ${effectiveUrl} (baseUrl: ${baseUrl})`);

      const proxyResponse = await proxyRequest({
        url: effectiveUrl,
        method,
        headers,
        body,
        timeoutMs,
        baseUrl: baseUrl || undefined,
        customProxy,
      });

      // Create a Response object from the proxy response
      const responseBody = typeof proxyResponse.body === 'string'
        ? proxyResponse.body
        : JSON.stringify(proxyResponse.body);

      return new Response(responseBody, {
        status: proxyResponse.status,
        statusText: proxyResponse.statusText,
        headers: new Headers({
          'Content-Type': 'application/json',
        }),
      });
    } catch (error) {
      console.error('[ProxyFetch] Request failed:', error);
      throw new Error(`Proxy fetch failed: ${error}`);
    }
  };
}

/**
 * Patch CCXT exchange instance to use proxy fetch
 */
export function patchExchangeWithProxy(exchange: any, customProxy?: string): void {
  if (!exchange) return;

  // Override the fetch method with exchange context
  exchange.fetch = createProxyFetch(exchange, customProxy);

  // Override the fetch2 method (CCXT internal)
  if (exchange.fetch2) {
    exchange.fetch2 = createProxyFetch(exchange, customProxy);
  }

  console.log(`[ProxyFetch] Patched ${exchange.id} exchange with proxy fetch${customProxy ? ' (custom proxy)' : ''}`);
}