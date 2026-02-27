/**
 * Network Proxy Service
 * 
 * Provides HTTP requests through the Rust backend to enable system proxy support
 * in Tauri WebView environment (where JavaScript fetch cannot use system proxy)
 */

import { invoke } from '@tauri-apps/api/core';

export interface ProxyRequestOptions {
  url: string;
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'HEAD';
  headers?: Record<string, string>;
  body?: string;
  timeoutMs?: number;
  baseUrl?: string;
  customProxy?: string;
}

export interface ProxyResponse {
  status: number;
  statusText: string;
  body: unknown;
}

/**
 * Make an HTTP request through the Rust backend (supports system proxy)
 */
export async function proxyRequest(options: ProxyRequestOptions): Promise<ProxyResponse> {
  try {
    const headersArray = options.headers
      ? Object.entries(options.headers).map(([key, value]) => [key, value] as [string, string])
      : undefined;

    console.log('[NetworkProxyService] Making proxy request:', {
      url: options.url,
      method: options.method || 'GET',
      baseUrl: options.baseUrl,
      customProxy: options.customProxy,
      timeoutMs: options.timeoutMs,
      headersCount: headersArray?.length || 0,
    });

    const response = await invoke<ProxyResponse>('proxy_http_request', {
      url: options.url,
      method: options.method || 'GET',
      headers: headersArray,
      body: options.body,
      timeoutMs: options.timeoutMs || 30000,
      baseUrl: options.baseUrl,
      customProxy: options.customProxy,
    });

    console.log('[NetworkProxyService] Proxy response:', {
      status: response.status,
      statusText: response.statusText,
      bodyLength: JSON.stringify(response.body).length,
    });

    return response;
  } catch (error) {
    console.error('[NetworkProxyService] Proxy request failed:', error);
    throw error;
  }
}

/**
 * Test if proxy request is working
 */
export async function testProxyConnection(url: string = 'https://api.kraken.com/0/public/Time'): Promise<boolean> {
  try {
    const response = await proxyRequest({
      url,
      method: 'GET',
      timeoutMs: 10000,
    });
    return response.status === 200;
  } catch (error) {
    console.error('[NetworkProxyService] Proxy connection test failed:', error);
    return false;
  }
}

/**
 * Get network information from Rust backend
 */
export async function getNetworkInfo(): Promise<{
  timeoutSeconds: number;
  retryCount: number;
  proxyEnabled: boolean;
  proxyUrl: string | null;
}> {
  try {
    const info = await invoke<Record<string, unknown>>('get_network_info');
    return {
      timeoutSeconds: info.timeoutSeconds as number,
      retryCount: info.retryCount as number,
      proxyEnabled: info.proxyEnabled as boolean,
      proxyUrl: info.proxyUrl as string | null,
    };
  } catch (error) {
    console.error('[NetworkProxyService] Failed to get network info:', error);
    return {
      timeoutSeconds: 30,
      retryCount: 3,
      proxyEnabled: false,
      proxyUrl: null,
    };
  }
}