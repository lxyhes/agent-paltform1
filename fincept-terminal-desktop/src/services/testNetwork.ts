/**
 * Network testing utilities
 */

import { invoke } from '@tauri-apps/api/core';
import { getNetworkInfo } from './networkProxyService';

/**
 * Test network connection through Rust backend
 */
export async function testKrakenConnection(): Promise<{
  success: boolean;
  message: string;
  proxyEnabled: boolean;
  proxyUrl: string | null;
}> {
  try {
    // Get network info
    const networkInfo = await getNetworkInfo();

    // Test connection to Kraken
    const testResult = await invoke<boolean>('test_network_connection', {
      url: 'https://api.kraken.com/0/public/Time',
    });

    return {
      success: testResult,
      message: testResult
        ? 'Connection successful'
        : 'Connection failed (timeout or network error)',
      proxyEnabled: networkInfo.proxyEnabled,
      proxyUrl: networkInfo.proxyUrl,
    };
  } catch (error) {
    return {
      success: false,
      message: `Test failed: ${error}`,
      proxyEnabled: false,
      proxyUrl: null,
    };
  }
}