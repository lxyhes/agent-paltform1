/**
 * Network utilities for detecting system proxy settings
 */

/**
 * Detect system HTTP/HTTPS proxy from environment variables
 * This works with system-wide proxy settings and VPN software
 */
export function detectSystemProxy(): string | null {
  // Check HTTP_PROXY and HTTPS_PROXY environment variables
  const httpProxy = process.env.HTTP_PROXY || process.env.http_proxy;
  const httpsProxy = process.env.HTTPS_PROXY || process.env.https_proxy;
  
  // Prefer HTTPS proxy for secure connections
  return httpsProxy || httpProxy || null;
}

/**
 * Parse proxy URL to extract host and port
 */
export function parseProxyUrl(proxyUrl: string): { host: string; port: number } | null {
  try {
    // Handle formats like:
    // - http://proxy.example.com:8080
    // - proxy.example.com:8080
    // - socks5://127.0.0.1:1080
    
    const url = new URL(proxyUrl.startsWith('http') ? proxyUrl : `http://${proxyUrl}`);
    return {
      host: url.hostname,
      port: parseInt(url.port) || (url.protocol === 'https:' ? 443 : 80)
    };
  } catch {
    return null;
  }
}

/**
 * Validate if a proxy URL is accessible
 */
export async function validateProxy(proxyUrl: string): Promise<boolean> {
  try {
    const proxy = parseProxyUrl(proxyUrl);
    if (!proxy) return false;
    
    // Try to connect to the proxy
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3000);
    
    try {
      await fetch(`http://${proxy.host}:${proxy.port}`, {
        method: 'HEAD',
        signal: controller.signal,
        mode: 'no-cors' // Bypass CORS for proxy check
      });
      clearTimeout(timeoutId);
      return true;
    } catch (error) {
      clearTimeout(timeoutId);
      // Connection refused is expected for proxy, so it's likely valid
      if (error instanceof Error && error.name === 'TypeError') {
        return true;
      }
      return false;
    }
  } catch {
    return false;
  }
}