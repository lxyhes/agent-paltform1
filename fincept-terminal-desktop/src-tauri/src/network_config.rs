// Network Configuration Module
// 解决网络连接超时和代理问题

use std::time::Duration;

/// 获取默认的请求超时设置
pub fn get_default_timeout() -> Duration {
    Duration::from_secs(30)
}

/// 获取重试次数
pub fn get_retry_count() -> u32 {
    3
}

/// 检查是否需要代理
pub fn should_use_proxy() -> bool {
    // 检查环境变量
    std::env::var("HTTP_PROXY").is_ok() || 
    std::env::var("HTTPS_PROXY").is_ok() ||
    std::env::var("http_proxy").is_ok() ||
    std::env::var("https_proxy").is_ok()
}

/// 获取代理URL
pub fn get_proxy_url() -> Option<String> {
    std::env::var("HTTPS_PROXY")
        .or_else(|_| std::env::var("https_proxy"))
        .or_else(|_| std::env::var("HTTP_PROXY"))
        .or_else(|_| std::env::var("http_proxy"))
        .ok()
}

/// 配置 reqwest 客户端
pub fn create_http_client() -> Result<reqwest::Client, reqwest::Error> {
    let mut builder = reqwest::Client::builder()
        .timeout(get_default_timeout())
        .connect_timeout(Duration::from_secs(10))
        .pool_idle_timeout(Duration::from_secs(90))
        .pool_max_idle_per_host(10)
        .tcp_keepalive(Duration::from_secs(60));

    // 如果设置了代理，使用代理
    if let Ok(proxy_url) = std::env::var("HTTPS_PROXY")
        .or_else(|_| std::env::var("https_proxy"))
    {
        println!("[NetworkConfig] Using HTTPS proxy: {}", proxy_url);
        let proxy = reqwest::Proxy::https(&proxy_url)?;
        builder = builder.proxy(proxy);
    }

    if let Ok(proxy_url) = std::env::var("HTTP_PROXY")
        .or_else(|_| std::env::var("http_proxy"))
    {
        println!("[NetworkConfig] Using HTTP proxy: {}", proxy_url);
        let proxy = reqwest::Proxy::http(&proxy_url)?;
        builder = builder.proxy(proxy);
    }

    if !should_use_proxy() {
        println!("[NetworkConfig] No proxy configured, using direct connection");
    }

    builder.build()
}

/// Tauri 命令：测试网络连接（支持自定义代理）
#[tauri::command]
pub async fn test_network_connection(url: String, custom_proxy: Option<String>) -> Result<bool, String> {
    println!("[NetworkConfig] test_network_connection called:");
    println!("  url: {}", url);
    println!("  custom_proxy: {:?}", custom_proxy);

    let mut builder = reqwest::Client::builder()
        .timeout(Duration::from_secs(30))
        .connect_timeout(Duration::from_secs(10));

    // 使用自定义代理（优先级最高）
    if let Some(ref proxy_url) = custom_proxy {
        println!("[NetworkConfig] Using custom proxy: {}", proxy_url);

        // 根据代理 URL 协议类型选择正确的代理类型
        if proxy_url.starts_with("socks5://") {
            // SOCKS5 代理
            match reqwest::Proxy::all(proxy_url) {
                Ok(proxy) => {
                    println!("[NetworkConfig] Successfully created SOCKS5 proxy");
                    builder = builder.proxy(proxy);
                }
                Err(e) => {
                    println!("[NetworkConfig] Failed to create SOCKS5 proxy: {}", e);
                }
            }
        } else {
            // HTTP/HTTPS 代理
            match reqwest::Proxy::https(proxy_url) {
                Ok(proxy) => {
                    println!("[NetworkConfig] Successfully created HTTPS proxy");
                    builder = builder.proxy(proxy);
                }
                Err(_) => {
                    println!("[NetworkConfig] Failed to create HTTPS proxy, trying HTTP proxy");
                    match reqwest::Proxy::http(proxy_url) {
                        Ok(proxy) => {
                            println!("[NetworkConfig] Successfully created HTTP proxy");
                            builder = builder.proxy(proxy);
                        }
                        Err(e) => {
                            println!("[NetworkConfig] Failed to create HTTP proxy: {}", e);
                        }
                    }
                }
            }
        }
    }
    // 否则使用系统代理
    else {
        println!("[NetworkConfig] Checking system proxy...");
        if let Ok(proxy_url) = std::env::var("HTTPS_PROXY")
            .or_else(|_| std::env::var("https_proxy"))
        {
            println!("[NetworkConfig] Using HTTPS proxy: {}", proxy_url);
            if let Ok(proxy) = reqwest::Proxy::https(&proxy_url) {
                builder = builder.proxy(proxy);
            }
        }

        if let Ok(proxy_url) = std::env::var("HTTP_PROXY")
            .or_else(|_| std::env::var("http_proxy"))
        {
            println!("[NetworkConfig] Using HTTP proxy: {}", proxy_url);
            if let Ok(proxy) = reqwest::Proxy::http(&proxy_url) {
                builder = builder.proxy(proxy);
            }
        }

        if !should_use_proxy() {
            println!("[NetworkConfig] No proxy configured, using direct connection");
        }
    }

    let client = builder.build()
        .map_err(|e| format!("创建 HTTP 客户端失败: {}", e))?;

    println!("[NetworkConfig] Sending test request to {}...", url);

    match client.get(&url).send().await {
        Ok(response) => {
            println!("[NetworkConfig] Test response status: {}", response.status());
            Ok(response.status().is_success())
        }
        Err(e) => {
            println!("[NetworkConfig] Test request failed: {}", e);
            Err(format!("连接失败: {}", e))
        }
    }
}

/// Tauri 命令：获取网络配置信息
#[tauri::command]
pub fn get_network_info() -> serde_json::Value {
    serde_json::json!({
        "timeout_seconds": get_default_timeout().as_secs(),
        "retry_count": get_retry_count(),
        "proxy_enabled": should_use_proxy(),
        "proxy_url": get_proxy_url(),
    })
}

/// Tauri 命令：通过 Rust 后端发起 HTTP 请求（支持系统代理）
/// 用于解决 Tauri WebView 中 JavaScript fetch 无法使用系统代理的问题
#[tauri::command]
pub async fn proxy_http_request(
    url: String,
    method: Option<String>,
    headers: Option<Vec<(String, String)>>,
    body: Option<String>,
    timeout_ms: Option<u64>,
    base_url: Option<String>,
    custom_proxy: Option<String>,
) -> Result<serde_json::Value, String> {
    println!("[NetworkConfig] proxy_http_request called with:");
    println!("  url: {}", url);
    println!("  base_url: {:?}", base_url);
    println!("  custom_proxy: {:?}", custom_proxy);
    println!("  timeout_ms: {:?}", timeout_ms);

    let mut builder = reqwest::Client::builder()
        .timeout(Duration::from_millis(timeout_ms.unwrap_or(30000)))
        .connect_timeout(Duration::from_secs(10))
        .pool_idle_timeout(Duration::from_secs(90))
        .pool_max_idle_per_host(10)
        .tcp_keepalive(Duration::from_secs(60));

    // 使用自定义代理（优先级最高）
    if let Some(ref proxy_url) = custom_proxy {
        println!("[NetworkConfig] Using custom proxy: {}", proxy_url);

        // 根据代理 URL 协议类型选择正确的代理类型
        if proxy_url.starts_with("socks5://") {
            // SOCKS5 代理
            match reqwest::Proxy::all(proxy_url) {
                Ok(proxy) => {
                    println!("[NetworkConfig] Successfully created SOCKS5 proxy");
                    builder = builder.proxy(proxy);
                }
                Err(e) => {
                    println!("[NetworkConfig] Failed to create SOCKS5 proxy: {}", e);
                }
            }
        } else {
            // HTTP/HTTPS 代理
            match reqwest::Proxy::https(proxy_url) {
                Ok(proxy) => {
                    println!("[NetworkConfig] Successfully created HTTPS proxy");
                    builder = builder.proxy(proxy);
                }
                Err(_) => {
                    println!("[NetworkConfig] Failed to create HTTPS proxy, trying HTTP proxy");
                    match reqwest::Proxy::http(proxy_url) {
                        Ok(proxy) => {
                            println!("[NetworkConfig] Successfully created HTTP proxy");
                            builder = builder.proxy(proxy);
                        }
                        Err(e) => {
                            println!("[NetworkConfig] Failed to create HTTP proxy: {}", e);
                        }
                    }
                }
            }
        }
    }
    // 否则使用系统代理
    else {
        println!("[NetworkConfig] Checking system proxy...");
        if let Ok(proxy_url) = std::env::var("HTTPS_PROXY")
            .or_else(|_| std::env::var("https_proxy"))
        {
            println!("[NetworkConfig] Using HTTPS proxy: {}", proxy_url);
            if let Ok(proxy) = reqwest::Proxy::https(&proxy_url) {
                builder = builder.proxy(proxy);
            }
        }

        if let Ok(proxy_url) = std::env::var("HTTP_PROXY")
            .or_else(|_| std::env::var("http_proxy"))
        {
            println!("[NetworkConfig] Using HTTP proxy: {}", proxy_url);
            if let Ok(proxy) = reqwest::Proxy::http(&proxy_url) {
                builder = builder.proxy(proxy);
            }
        }

        if !should_use_proxy() {
            println!("[NetworkConfig] No proxy configured, using direct connection");
        }
    }

    let client = builder.build()
        .map_err(|e| format!("创建 HTTP 客户端失败: {}", e))?;

    println!("[NetworkConfig] HTTP client created successfully");

    // 构建完整 URL（处理相对路径）
    let full_url = if url.starts_with("http://") || url.starts_with("https://") {
        url
    } else if let Some(base) = base_url {
        // 移除 base_url 末尾的斜杠和 url 开头的斜杠，避免重复
        let base_trimmed = base.trim_end_matches('/');
        let url_trimmed = url.trim_start_matches('/');
        format!("{}/{}", base_trimmed, url_trimmed)
    } else {
        return Err(format!("相对 URL 需要 base_url 参数: {}", url));
    };

    println!("[NetworkConfig] Full URL: {}", full_url);

    let method_str = method.unwrap_or_else(|| "GET".to_string());

    let mut request_builder = match method_str.as_str() {
        "GET" => client.get(&full_url),
        "POST" => client.post(&full_url),
        "PUT" => client.put(&full_url),
        "DELETE" => client.delete(&full_url),
        "HEAD" => client.head(&full_url),
        _ => return Err(format!("不支持的 HTTP 方法: {}", method_str)),
    };

    // 添加请求头
    if let Some(headers_list) = headers {
        for (key, value) in headers_list {
            request_builder = request_builder.header(&key, &value);
        }
    }

    // 添加请求体
    if let Some(body_str) = body {
        request_builder = request_builder.body(body_str);
    }

    println!("[NetworkConfig] Sending {} request...", method_str);

    // 发送请求
    let response = request_builder
        .send()
        .await
        .map_err(|e| format!("请求失败: {}", e))?;

    let status = response.status().as_u16();
    let status_text = response.status().to_string();

    println!("[NetworkConfig] Response received: {} {}", status, status_text);

    // 读取响应体
    let response_body = response
        .text()
        .await
        .map_err(|e| format!("读取响应体失败: {}", e))?;

    println!("[NetworkConfig] Response body preview: {}", &response_body.chars().take(500).collect::<String>());

    // 尝试解析为 JSON
    let json_body: serde_json::Value = serde_json::from_str(&response_body)
        .unwrap_or_else(|_| serde_json::Value::String(response_body));

    Ok(serde_json::json!({
        "status": status,
        "status_text": status_text,
        "body": json_body,
    }))
}
