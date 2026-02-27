// QuantPlatform Service Manager
// 自动管理 FactorHub 和 FutureAgent 服务的启动和停止

use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::path::PathBuf;
use tauri::AppHandle;
use serde::{Serialize, Deserialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ServiceStatus {
    pub name: String,
    pub running: bool,
    pub port: u16,
    pub url: String,
    pub message: Option<String>,
}

pub struct QuantPlatformService {
    factorhub_process: Arc<Mutex<Option<Child>>>,
    future_agent_process: Arc<Mutex<Option<Child>>>,
    app_handle: Arc<Mutex<Option<AppHandle>>>,
    setup_complete: Arc<Mutex<bool>>,
}

impl QuantPlatformService {
    pub fn new() -> Self {
        Self {
            factorhub_process: Arc::new(Mutex::new(None)),
            future_agent_process: Arc::new(Mutex::new(None)),
            app_handle: Arc::new(Mutex::new(None)),
            setup_complete: Arc::new(Mutex::new(false)),
        }
    }

    pub fn set_app_handle(&self, handle: AppHandle) {
        let mut app = self.app_handle.lock().unwrap();
        *app = Some(handle);
    }

    /// 获取项目根目录
    fn get_project_root(&self) -> Option<PathBuf> {
        // 首先尝试从当前工作目录查找
        if let Ok(cwd) = std::env::current_dir() {
            let cwd_str = cwd.to_string_lossy();
            
            // 如果在 QuantPlatform 目录内
            if cwd_str.contains("QuantPlatform") {
                // 找到 QuantPlatform 根目录
                let mut path = cwd.clone();
                while let Some(parent) = path.parent() {
                    if parent.join("services").exists() {
                        return Some(parent.to_path_buf());
                    }
                    if parent.file_name()
                        .map(|n| n.to_string_lossy().contains("QuantPlatform"))
                        .unwrap_or(false) {
                        return Some(parent.to_path_buf());
                    }
                    path = parent.to_path_buf();
                }
                return Some(cwd);
            }
            
            // 如果在 fincept-terminal-desktop 目录内
            if cwd_str.contains("fincept-terminal-desktop") {
                // 向上查找直到找到 QuantPlatform 或创建路径
                let mut path = cwd.clone();
                while let Some(parent) = path.parent() {
                    // 检查同级目录是否有 QuantPlatform
                    let quantplatform_sibling = parent.join("QuantPlatform");
                    if quantplatform_sibling.exists() {
                        return Some(quantplatform_sibling);
                    }
                    // 检查父目录是否有 services
                    if parent.join("services").exists() {
                        return Some(parent.to_path_buf());
                    }
                    path = parent.to_path_buf();
                }
            }
        }
        
        // 尝试从可执行文件路径推断（生产环境）
        if let Ok(exe_path) = std::env::current_exe() {
            if let Some(parent) = exe_path.parent() {
                // exe 通常在 target/debug 或 target/release
                if let Some(target) = parent.parent() {
                    if let Some(project_root) = target.parent() {
                        // 检查是否有 QuantPlatform 子目录
                        let quantplatform_path = project_root.join("QuantPlatform");
                        if quantplatform_path.exists() {
                            return Some(quantplatform_path);
                        }
                        // 检查当前目录是否是 QuantPlatform
                        if project_root.join("services").exists() {
                            return Some(project_root.to_path_buf());
                        }
                    }
                }
            }
        }
        
        // 最后尝试固定路径（开发环境常用路径）
        let possible_paths = [
            PathBuf::from("E:\\work_qihuo\\QuantPlatform"),
            PathBuf::from("C:\\work_qihuo\\QuantPlatform"),
            PathBuf::from("..\\..\\QuantPlatform"),
            PathBuf::from("..\\QuantPlatform"),
        ];
        
        for path in &possible_paths {
            if path.exists() && path.join("services").exists() {
                return Some(path.clone());
            }
        }
        
        None
    }

    /// 检查 Python 是否可用
    fn check_python(&self) -> Result<String, String> {
        // 尝试 python 命令
        if Command::new("python").arg("--version").output().is_ok() {
            return Ok("python".to_string());
        }
        // 尝试 python3 命令
        if Command::new("python3").arg("--version").output().is_ok() {
            return Ok("python3".to_string());
        }
        // 尝试 py 命令 (Windows)
        #[cfg(target_os = "windows")]
        if Command::new("py").arg("--version").output().is_ok() {
            return Ok("py".to_string());
        }
        
        Err("未找到 Python，请安装 Python 3.8+".to_string())
    }

    /// 检查端口是否被占用
    fn is_port_in_use(&self, port: u16) -> bool {
        // 尝试连接端口，如果成功说明端口已被占用
        std::net::TcpStream::connect(format!("127.0.0.1:{}", port)).is_ok()
    }

    /// 杀死占用指定端口的进程
    fn kill_process_on_port(&self, port: u16) -> Result<(), String> {
        #[cfg(target_os = "windows")]
        {
            // Windows: 使用 netstat 和 taskkill
            let output = Command::new("netstat")
                .args(&["-ano", "-p", "tcp"])
                .output()
                .map_err(|e| format!("执行 netstat 失败: {}", e))?;

            let stdout = String::from_utf8_lossy(&output.stdout);
            let mut killed_pids = Vec::new();

            for line in stdout.lines() {
                // 解析 netstat 输出，查找占用端口的进程
                // 示例行: TCP    0.0.0.0:8501    0.0.0.0:0    LISTENING    12345
                if line.contains(&format!(":{}", port)) && line.contains("LISTENING") {
                    let parts: Vec<&str> = line.split_whitespace().collect();
                    if parts.len() >= 5 {
                        if let Ok(pid) = parts[4].parse::<u32>() {
                            if !killed_pids.contains(&pid) {
                                killed_pids.push(pid);
                            }
                        }
                    }
                }
            }

            // 杀死所有找到的进程
            for pid in killed_pids.iter() {
                // 使用 taskkill /F 强制杀死进程
                let kill_result = Command::new("taskkill")
                    .args(&["/F", "/PID", &pid.to_string(), "/T"])  // /T 杀死子进程
                    .output();

                match kill_result {
                    Ok(kill_output) => {
                        if kill_output.status.success() {
                            println!("[INFO] 已杀死占用端口 {} 的进程 PID: {} (包括子进程)", port, pid);
                        } else {
                            let stderr = String::from_utf8_lossy(&kill_output.stderr);
                            println!("[WARN] 杀死进程 PID {} 失败: {}", pid, stderr);
                        }
                    }
                    Err(e) => {
                        println!("[WARN] 杀死进程 PID {} 失败: {}", pid, e);
                    }
                }
            }

            if !killed_pids.is_empty() {
                // 等待端口释放，多次重试
                for attempt in 0..5 {
                    std::thread::sleep(std::time::Duration::from_millis(500));
                    if !self.is_port_in_use(port) {
                        println!("[INFO] 端口 {} 已在尝试 {} 次后释放", port, attempt + 1);
                        break;
                    }
                }
            }

            Ok(())
        }

        #[cfg(not(target_os = "windows"))]
        {
            // Unix/Linux/Mac: 使用 lsof 或 fuser
            let output = Command::new("lsof")
                .args(&["-ti", &format!(":{}", port)])
                .output();

            match output {
                Ok(lsof_output) => {
                    let pids = String::from_utf8_lossy(&lsof_output.stdout);
                    for pid in pids.lines() {
                        if let Ok(pid_num) = pid.parse::<u32>() {
                            // 使用 kill -9 强制杀死进程及其子进程
                            let _ = Command::new("pkill")
                                .args(&["-9", "-P", &pid_num.to_string()])
                                .output();
                            let _ = Command::new("kill")
                                .args(&["-9", &pid_num.to_string()])
                                .output();
                            println!("[INFO] 已杀死占用端口 {} 的进程 PID: {}", port, pid_num);
                        }
                    }
                    // 等待端口释放，多次重试
                    for attempt in 0..5 {
                        std::thread::sleep(std::time::Duration::from_millis(500));
                        if !self.is_port_in_use(port) {
                            println!("[INFO] 端口 {} 已在尝试 {} 次后释放", port, attempt + 1);
                            break;
                        }
                    }
                    Ok(())
                }
                Err(_) => {
                    // lsof 不可用，尝试 fuser
                    let output = Command::new("fuser")
                        .args(&["-k", "-9", &format!("{}/tcp", port)])
                        .output();
                    match output {
                        Ok(_) => {
                            // 等待端口释放，多次重试
                            for attempt in 0..5 {
                                std::thread::sleep(std::time::Duration::from_millis(500));
                                if !self.is_port_in_use(port) {
                                    println!("[INFO] 端口 {} 已在尝试 {} 次后释放", port, attempt + 1);
                                    break;
                                }
                            }
                            Ok(())
                        }
                        Err(e) => Err(format!("无法杀死占用端口 {} 的进程: {}", port, e))
                    }
                }
            }
        }
    }

    /// 检查并安装依赖
    fn ensure_dependencies(&self, service_path: &PathBuf, service_name: &str) -> Result<(), String> {
        let requirements_file = service_path.join("requirements.txt");
        
        if !requirements_file.exists() {
            println!("[WARN] {} 没有 requirements.txt，跳过依赖检查", service_name);
            return Ok(());
        }

        println!("[INFO] 检查 {} 依赖...", service_name);
        
        let python = self.check_python()?;
        
        // 尝试安装依赖
        let output = Command::new(&python)
            .args(&["-m", "pip", "install", "-r", requirements_file.to_str().unwrap()])
            .current_dir(service_path)
            .output()
            .map_err(|e| format!("安装 {} 依赖失败: {}", service_name, e))?;
        
        if output.status.success() {
            println!("[OK] {} 依赖已就绪", service_name);
        } else {
            let stderr = String::from_utf8_lossy(&output.stderr);
            println!("[WARN] {} 依赖安装可能有 issues: {}", service_name, stderr);
            // 不返回错误，继续尝试启动
        }
        
        Ok(())
    }

    /// 检查 Streamlit 是否安装
    fn ensure_streamlit(&self) -> Result<(), String> {
        let python = self.check_python()?;
        
        let output = Command::new(&python)
            .args(&["-m", "streamlit", "--version"])
            .output();
        
        if output.is_err() || !output.unwrap().status.success() {
            println!("[INFO] 安装 Streamlit...");
            let install_output = Command::new(&python)
                .args(&["-m", "pip", "install", "streamlit"])
                .output()
                .map_err(|e| format!("安装 Streamlit 失败: {}", e))?;
            
            if !install_output.status.success() {
                return Err("无法安装 Streamlit".to_string());
            }
        }
        
        Ok(())
    }

    /// 执行完整的设置流程
    pub fn setup_environment(&self) -> Result<(), String> {
        let mut setup_complete = self.setup_complete.lock().unwrap();
        if *setup_complete {
            return Ok(());
        }

        println!("[INFO] 正在初始化 QuantPlatform 环境...");

        // 1. 检查 Python
        let python = self.check_python()?;
        println!("[OK] Python 已找到: {}", python);

        // 2. 确保 Streamlit 安装
        self.ensure_streamlit()?;
        println!("[OK] Streamlit 已就绪");

        // 3. 获取项目路径
        let project_root = self.get_project_root()
            .ok_or_else(|| "无法找到项目根目录".to_string())?;
        println!("[INFO] 项目目录: {:?}", project_root);

        // 4. 安装 FactorHub 依赖
        let factorhub_path = project_root.join("services").join("factorhub");
        if factorhub_path.exists() {
            self.ensure_dependencies(&factorhub_path, "FactorHub")?;
        }

        // 5. 安装 FutureAgent 依赖
        let future_agent_path = project_root.join("services").join("future-agent");
        if future_agent_path.exists() {
            self.ensure_dependencies(&future_agent_path, "FutureAgent")?;
        }

        *setup_complete = true;
        println!("[OK] 环境初始化完成");
        
        Ok(())
    }

    /// 启动 FactorHub 服务
    pub fn start_factorhub(&self) -> Result<ServiceStatus, String> {
        // 先检查端口是否已被占用（其他进程已启动）
        if self.is_port_in_use(8501) {
            println!("[INFO] FactorHub 端口 8501 已被占用，正在停止占用进程...");

            // 先停止本进程启动的服务
            let _ = self.stop_factorhub_internal();

            // 等待一小段时间让端口释放
            std::thread::sleep(std::time::Duration::from_millis(1000));

            // 如果端口仍被占用，杀死占用端口的进程
            if self.is_port_in_use(8501) {
                if let Err(e) = self.kill_process_on_port(8501) {
                    println!("[WARN] 无法停止占用端口的进程: {}", e);
                    return Ok(ServiceStatus {
                        name: "FactorHub".to_string(),
                        running: false,
                        port: 8501,
                        url: "http://localhost:8501".to_string(),
                        message: Some(format!("端口被占用且无法释放: {}", e)),
                    });
                }
            }

            // 再次检查端口是否释放
            if self.is_port_in_use(8501) {
                return Ok(ServiceStatus {
                    name: "FactorHub".to_string(),
                    running: false,
                    port: 8501,
                    url: "http://localhost:8501".to_string(),
                    message: Some("端口仍被占用，请手动检查".to_string()),
                });
            }

            println!("[INFO] 端口 8501 已释放，准备启动服务");
        }

        // 先执行环境设置
        if let Err(e) = self.setup_environment() {
            return Ok(ServiceStatus {
                name: "FactorHub".to_string(),
                running: false,
                port: 8501,
                url: "http://localhost:8501".to_string(),
                message: Some(format!("环境设置失败: {}", e)),
            });
        }

        let mut process_guard = self.factorhub_process.lock().unwrap();
        
        // 检查是否已经在运行（本进程已启动）
        if let Some(ref mut child) = *process_guard {
            match child.try_wait() {
                Ok(None) => {
                    return Ok(ServiceStatus {
                        name: "FactorHub".to_string(),
                        running: true,
                        port: 8501,
                        url: "http://localhost:8501".to_string(),
                        message: None,
                    });
                }
                _ => {
                    *process_guard = None;
                }
            }
        }

        let project_root = self.get_project_root()
            .ok_or_else(|| "无法找到项目根目录".to_string())?;
        
        let factorhub_path = project_root.join("services").join("factorhub");
        
        if !factorhub_path.exists() {
            return Ok(ServiceStatus {
                name: "FactorHub".to_string(),
                running: false,
                port: 8501,
                url: "http://localhost:8501".to_string(),
                message: Some(format!("目录不存在: {:?}", factorhub_path)),
            });
        }

        let python = self.check_python()?;

        // 启动 FactorHub - 直接启动 ui/app.py，避免 main.py 的双重启动问题
        let child = Command::new(&python)
            .args(&[
                "-m", "streamlit", "run", "ui/app.py",
                "--server.port", "8501",
                "--server.address", "0.0.0.0",
                "--server.headless", "true",
                "--server.enableCORS", "false",
                "--browser.gatherUsageStats", "false",
            ])
            .current_dir(&factorhub_path)
            .env("STREAMLIT_SERVER_HEADLESS", "true")
            .env("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
            .env("PYTHONIOENCODING", "utf-8")
            .env("PYTHONUTF8", "1")
            .env("PYTHON_GC_THRESHOLD", "700,10,10")  // 更积极的垃圾回收
            .stdout(Stdio::inherit())  // 继承父进程stdout，直接输出到控制台
            .stderr(Stdio::inherit())  // 继承父进程stderr，直接输出到控制台
            .spawn();

        match child {
            Ok(child) => {
                // stdout/stderr 已直接输出到控制台，无需额外监控线程
                *process_guard = Some(child);

                Ok(ServiceStatus {
                    name: "FactorHub".to_string(),
                    running: true,
                    port: 8501,
                    url: "http://localhost:8501".to_string(),
                    message: Some("服务启动中，请稍候...".to_string()),
                })
            }
            Err(e) => Ok(ServiceStatus {
                name: "FactorHub".to_string(),
                running: false,
                port: 8501,
                url: "http://localhost:8501".to_string(),
                message: Some(format!("启动失败: {}", e)),
            })
        }
    }

    /// 启动 FutureAgent 服务
    pub fn start_future_agent(&self) -> Result<ServiceStatus, String> {
        // 先检查端口是否已被占用（其他进程已启动）
        if self.is_port_in_use(8502) {
            println!("[INFO] FutureAgent 端口 8502 已被占用，正在停止占用进程...");

            // 先停止本进程启动的服务
            let _ = self.stop_future_agent_internal();

            // 等待一小段时间让端口释放
            std::thread::sleep(std::time::Duration::from_millis(1000));

            // 如果端口仍被占用，杀死占用端口的进程
            if self.is_port_in_use(8502) {
                if let Err(e) = self.kill_process_on_port(8502) {
                    println!("[WARN] 无法停止占用端口的进程: {}", e);
                    return Ok(ServiceStatus {
                        name: "FutureAgent".to_string(),
                        running: false,
                        port: 8502,
                        url: "http://localhost:8502".to_string(),
                        message: Some(format!("端口被占用且无法释放: {}", e)),
                    });
                }
            }

            // 再次检查端口是否释放
            if self.is_port_in_use(8502) {
                return Ok(ServiceStatus {
                    name: "FutureAgent".to_string(),
                    running: false,
                    port: 8502,
                    url: "http://localhost:8502".to_string(),
                    message: Some("端口仍被占用，请手动检查".to_string()),
                });
            }

            println!("[INFO] 端口 8502 已释放，准备启动服务");
        }

        // 先执行环境设置
        if let Err(e) = self.setup_environment() {
            return Ok(ServiceStatus {
                name: "FutureAgent".to_string(),
                running: false,
                port: 8502,
                url: "http://localhost:8502".to_string(),
                message: Some(format!("环境设置失败: {}", e)),
            });
        }

        let mut process_guard = self.future_agent_process.lock().unwrap();
        
        // 检查是否已经在运行（本进程已启动）
        if let Some(ref mut child) = *process_guard {
            match child.try_wait() {
                Ok(None) => {
                    return Ok(ServiceStatus {
                        name: "FutureAgent".to_string(),
                        running: true,
                        port: 8502,
                        url: "http://localhost:8502".to_string(),
                        message: None,
                    });
                }
                _ => {
                    *process_guard = None;
                }
            }
        }

        let project_root = self.get_project_root()
            .ok_or_else(|| "无法找到项目根目录".to_string())?;
        
        let future_agent_path = project_root.join("services").join("future-agent");
        
        if !future_agent_path.exists() {
            return Ok(ServiceStatus {
                name: "FutureAgent".to_string(),
                running: false,
                port: 8502,
                url: "http://localhost:8502".to_string(),
                message: Some(format!("目录不存在: {:?}", future_agent_path)),
            });
        }

        // 查找主界面文件
        let agents_dir = future_agent_path.join("src").join("agents");
        let mut ui_file = None;
        
        if agents_dir.exists() {
            if let Ok(entries) = std::fs::read_dir(&agents_dir) {
                for entry in entries.flatten() {
                    let path = entry.path();
                    if let Some(name) = path.file_name() {
                        let name_str = name.to_string_lossy();
                        if name_str.ends_with(".py") && 
                           (name_str.contains("界面") || name_str.contains("完整版") || name_str.contains("TradingAgents")) {
                            ui_file = Some(path);
                            break;
                        }
                    }
                }
            }
        }

        let ui_file = match ui_file {
            Some(f) => f,
            None => return Ok(ServiceStatus {
                name: "FutureAgent".to_string(),
                running: false,
                port: 8502,
                url: "http://localhost:8502".to_string(),
                message: Some("未找到 FutureAgent 界面文件".to_string()),
            })
        };

        let python = self.check_python()?;

        // 启动 FutureAgent - 开发模式下输出到控制台
        let child = Command::new(&python)
            .args(&[
                "-m", "streamlit", "run", ui_file.to_str().unwrap(),
                "--server.port", "8502",
                "--server.headless", "true",
                "--server.enableCORS", "false",
                "--browser.gatherUsageStats", "false",
            ])
            .current_dir(&future_agent_path)
            .env("STREAMLIT_SERVER_HEADLESS", "true")
            .env("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
            .env("PYTHONIOENCODING", "utf-8")
            .env("PYTHONUTF8", "1")
            .env("PYTHON_GC_THRESHOLD", "700,10,10")  // 更积极的垃圾回收
            .stdout(Stdio::inherit())  // 继承父进程stdout，直接输出到控制台
            .stderr(Stdio::inherit())  // 继承父进程stderr，直接输出到控制台
            .spawn();

        match child {
            Ok(child) => {
                // stdout/stderr 已直接输出到控制台，无需额外监控线程
                *process_guard = Some(child);

                Ok(ServiceStatus {
                    name: "FutureAgent".to_string(),
                    running: true,
                    port: 8502,
                    url: "http://localhost:8502".to_string(),
                    message: Some("服务启动中，请稍候...".to_string()),
                })
            }
            Err(e) => Ok(ServiceStatus {
                name: "FutureAgent".to_string(),
                running: false,
                port: 8502,
                url: "http://localhost:8502".to_string(),
                message: Some(format!("启动失败: {}", e)),
            })
        }
    }

    /// 启动所有服务
    pub fn start_all_services(&self) -> Vec<ServiceStatus> {
        vec![
            self.start_factorhub().unwrap_or_else(|e| ServiceStatus {
                name: "FactorHub".to_string(),
                running: false,
                port: 8501,
                url: "http://localhost:8501".to_string(),
                message: Some(e),
            }),
            self.start_future_agent().unwrap_or_else(|e| ServiceStatus {
                name: "FutureAgent".to_string(),
                running: false,
                port: 8502,
                url: "http://localhost:8502".to_string(),
                message: Some(e),
            }),
        ]
    }

    /// 内部停止 FactorHub（无锁版本，用于 start_factorhub 中避免死锁）
    fn stop_factorhub_internal(&self) -> Result<(), String> {
        let mut process_guard = self.factorhub_process.lock().unwrap();
        if let Some(mut child) = process_guard.take() {
            let _ = child.kill();
            let _ = child.wait();
            println!("🛑 FactorHub 已停止");
        }
        Ok(())
    }

    /// 停止 FactorHub
    pub fn stop_factorhub(&self) -> Result<(), String> {
        self.stop_factorhub_internal()
    }

    /// 内部停止 FutureAgent（无锁版本，用于 start_future_agent 中避免死锁）
    fn stop_future_agent_internal(&self) -> Result<(), String> {
        let mut process_guard = self.future_agent_process.lock().unwrap();
        if let Some(mut child) = process_guard.take() {
            let _ = child.kill();
            let _ = child.wait();
            println!("🛑 FutureAgent 已停止");
        }
        Ok(())
    }

    /// 停止 FutureAgent
    pub fn stop_future_agent(&self) -> Result<(), String> {
        self.stop_future_agent_internal()
    }

    /// 停止所有服务
    pub fn stop_all_services(&self) {
        let _ = self.stop_factorhub();
        let _ = self.stop_future_agent();
    }

    /// 获取所有服务状态
    pub fn get_all_status(&self) -> Vec<ServiceStatus> {
        let mut statuses = Vec::new();

        // FactorHub 状态
        let factorhub_running = self.factorhub_process.lock().unwrap().as_mut().map_or(false, |child| {
            matches!(child.try_wait(), Ok(None))
        });
        statuses.push(ServiceStatus {
            name: "FactorHub".to_string(),
            running: factorhub_running,
            port: 8501,
            url: "http://localhost:8501".to_string(),
            message: if factorhub_running { None } else { Some("未运行".to_string()) },
        });

        // FutureAgent 状态
        let future_agent_running = self.future_agent_process.lock().unwrap().as_mut().map_or(false, |child| {
            matches!(child.try_wait(), Ok(None))
        });
        statuses.push(ServiceStatus {
            name: "FutureAgent".to_string(),
            running: future_agent_running,
            port: 8502,
            url: "http://localhost:8502".to_string(),
            message: if future_agent_running { None } else { Some("未运行".to_string()) },
        });

        statuses
    }
}

impl Drop for QuantPlatformService {
    fn drop(&mut self) {
        self.stop_all_services();
    }
}

// 全局服务实例
use once_cell::sync::Lazy;
static QUANT_PLATFORM_SERVICE: Lazy<Arc<QuantPlatformService>> = 
    Lazy::new(|| Arc::new(QuantPlatformService::new()));

/// Tauri 命令：启动所有服务
#[tauri::command]
pub async fn start_quantplatform_services() -> Result<Vec<ServiceStatus>, String> {
    let statuses = QUANT_PLATFORM_SERVICE.start_all_services();
    
    // 等待服务启动
    tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
    
    Ok(statuses)
}

/// Tauri 命令：停止所有服务
#[tauri::command]
pub async fn stop_quantplatform_services() -> Result<(), String> {
    QUANT_PLATFORM_SERVICE.stop_all_services();
    Ok(())
}

/// 同步停止所有服务（用于应用关闭时）
pub fn stop_quantplatform_services_sync() {
    println!("🛑 正在停止 QuantPlatform 服务...");
    
    // 停止 FactorHub
    if let Err(e) = QUANT_PLATFORM_SERVICE.stop_factorhub() {
        println!("⚠️ 停止 FactorHub 时出错: {}", e);
    } else {
        println!("✅ FactorHub 已停止");
    }
    
    // 停止 FutureAgent
    if let Err(e) = QUANT_PLATFORM_SERVICE.stop_future_agent() {
        println!("⚠️ 停止 FutureAgent 时出错: {}", e);
    } else {
        println!("✅ FutureAgent 已停止");
    }
    
    println!("🎯 QuantPlatform 服务已清理完成");
}

/// Tauri 命令：获取服务状态
#[tauri::command]
pub fn get_quantplatform_status() -> Vec<ServiceStatus> {
    QUANT_PLATFORM_SERVICE.get_all_status()
}

/// 初始化 QuantPlatform 服务（在应用启动时调用）
pub fn init_quantplatform_service(app_handle: AppHandle) {
    QUANT_PLATFORM_SERVICE.set_app_handle(app_handle);
    
    // 在后台线程中启动服务
    std::thread::spawn(move || {
        println!("[INFO] 正在初始化 QuantPlatform 服务...");
        
        // 1. 设置环境（检查 Python、安装依赖）
        if let Err(e) = QUANT_PLATFORM_SERVICE.setup_environment() {
            println!("[ERROR] 环境初始化失败: {}", e);
            return;
        }
        
        // 2. 启动 FactorHub
        match QUANT_PLATFORM_SERVICE.start_factorhub() {
            Ok(status) => {
                if status.running {
                    println!("[OK] {} 启动中: {}", status.name, status.url);
                } else if let Some(msg) = &status.message {
                    println!("[ERROR] {} 启动失败: {}", status.name, msg);
                }
            }
            Err(e) => println!("[ERROR] FactorHub 启动失败: {}", e),
        }
        
        // 等待一下再启动下一个
        std::thread::sleep(std::time::Duration::from_secs(3));
        
        // 3. 启动 FutureAgent
        match QUANT_PLATFORM_SERVICE.start_future_agent() {
            Ok(status) => {
                if status.running {
                    println!("[OK] {} 启动中: {}", status.name, status.url);
                } else if let Some(msg) = &status.message {
                    println!("[ERROR] {} 启动失败: {}", status.name, msg);
                }
            }
            Err(e) => println!("[ERROR] FutureAgent 启动失败: {}", e),
        }
        
        println!("[OK] QuantPlatform 服务初始化完成");
    });
}
