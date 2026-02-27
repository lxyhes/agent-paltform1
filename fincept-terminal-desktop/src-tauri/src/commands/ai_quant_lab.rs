// AI Quant Lab Commands - Qlib and RD-Agent integration
// Uses direct subprocess execution to avoid worker pool socket issues on Windows
#![allow(dead_code)]
use crate::python;
use crate::setup::get_install_dir;
use std::process::Command;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x08000000;

// ============================================================================
// DEPENDENCY INSTALLATION
// ============================================================================

/// Install missing Python packages in the specified venv
async fn install_packages_in_venv(
    app: &tauri::AppHandle,
    venv_name: &str,
    packages: &[&str],
) -> Result<(), String> {
    let install_dir = get_install_dir(app)?;

    let python_exe = if cfg!(target_os = "windows") {
        install_dir.join(venv_name).join("Scripts").join("python.exe")
    } else {
        install_dir.join(venv_name).join("bin").join("python3")
    };

    if !python_exe.exists() {
        return Err(format!("Python not found at: {}", python_exe.display()));
    }

    // Find UV executable
    let uv_exe = if cfg!(target_os = "windows") {
        install_dir.join("python").join("Scripts").join("uv.exe")
    } else {
        install_dir.join("python").join("bin").join("uv")
    };

    let package_list = packages.join(" ");
    eprintln!("[AI Quant Lab] Installing packages: {}", package_list);

    let mut cmd = if uv_exe.exists() {
        let mut c = Command::new(&uv_exe);
        c.args(&[
            "pip", "install",
            "--python", python_exe.to_str().unwrap(),
            "--index-url", "https://pypi.org/simple",
            "--extra-index-url", "https://pypi.tuna.tsinghua.edu.cn/simple",
        ]);
        c
    } else {
        let mut c = Command::new(&python_exe);
        c.args(&["-m", "pip", "install", "-i", "https://pypi.org/simple", "--extra-index-url", "https://pypi.tuna.tsinghua.edu.cn/simple"]);
        c
    };

    // Add packages to install
    for pkg in packages {
        cmd.arg(pkg);
    }

    #[cfg(target_os = "windows")]
    cmd.creation_flags(CREATE_NO_WINDOW);

    let output = cmd.output()
        .map_err(|e| format!("Failed to install packages: {}", e))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("Package installation failed: {}", stderr));
    }

    eprintln!("[AI Quant Lab] Packages installed successfully");
    Ok(())
}

/// Check and install AI Quant Lab dependencies
#[tauri::command]
pub async fn ai_quant_lab_ensure_dependencies(app: tauri::AppHandle) -> Result<String, String> {
    eprintln!("[AI Quant Lab] Ensuring dependencies...");

    // Check Qlib availability first
    let qlib_status = qlib_check_status(app.clone()).await?;
    let qlib_parsed: serde_json::Value = serde_json::from_str(&qlib_status)
        .map_err(|e| format!("Failed to parse Qlib status: {}", e))?;

    let qlib_available = qlib_parsed["qlib_available"].as_bool().unwrap_or(false);

    if !qlib_available {
        eprintln!("[AI Quant Lab] Qlib not available, installing...");
        install_packages_in_venv(&app, "venv-numpy2", &["pyqlib==0.9.7"]).await?;
    }

    // Check RD-Agent availability
    let rdagent_status = rdagent_check_status(app.clone()).await?;
    let rdagent_parsed: serde_json::Value = serde_json::from_str(&rdagent_status)
        .map_err(|e| format!("Failed to parse RD-Agent status: {}", e))?;

    let rdagent_available = rdagent_parsed["rdagent_available"].as_bool().unwrap_or(false);

    if !rdagent_available {
        eprintln!("[AI Quant Lab] RD-Agent not available, installing...");
        install_packages_in_venv(&app, "venv-numpy2", &["rdagent==0.8.0"]).await?;
    }

    // Re-check status after installation
    let final_qlib = qlib_check_status(app.clone()).await?;
    let final_rdagent = rdagent_check_status(app.clone()).await?;

    let result = serde_json::json!({
        "success": true,
        "qlib_installed": !qlib_available,
        "rdagent_installed": !rdagent_available,
        "qlib_status": serde_json::from_str::<serde_json::Value>(&final_qlib).unwrap_or_default(),
        "rdagent_status": serde_json::from_str::<serde_json::Value>(&final_rdagent).unwrap_or_default(),
    });

    Ok(result.to_string())
}

// ============================================================================
// QLIB COMMANDS
// ============================================================================

/// Initialize Qlib with data provider
#[tauri::command]
pub async fn qlib_initialize(
    app: tauri::AppHandle,
    provider_uri: Option<String>,
    region: Option<String>,
) -> Result<String, String> {
    let uri = provider_uri.unwrap_or_else(|| "~/.qlib/qlib_data/cn_data".to_string());
    let reg = region.unwrap_or_else(|| "cn".to_string());

    let args = vec!["initialize".to_string(), uri, reg];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Check Qlib status and availability
#[tauri::command]
pub async fn qlib_check_status(app: tauri::AppHandle) -> Result<String, String> {
    let args = vec!["check_status".to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Download Qlib data for specified region
#[tauri::command]
pub async fn qlib_download_data(
    app: tauri::AppHandle,
    region: String,
) -> Result<String, String> {
    let args = vec!["download_data".to_string(), region];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// List available pre-trained models
#[tauri::command]
pub async fn qlib_list_models(app: tauri::AppHandle) -> Result<String, String> {
    let args = vec!["list_models".to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Get factor library information
#[tauri::command]
pub async fn qlib_get_factor_library(app: tauri::AppHandle) -> Result<String, String> {
    let args = vec!["get_factor_library".to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Fetch market data using Qlib
#[tauri::command]
pub async fn qlib_get_data(
    app: tauri::AppHandle,
    instruments: Vec<String>,
    start_date: String,
    end_date: String,
    fields: Option<Vec<String>>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "instruments": instruments,
        "start_date": start_date,
        "end_date": end_date,
        "fields": fields
    });

    let args = vec!["get_data".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Train a Qlib model
#[tauri::command]
pub async fn qlib_train_model(
    app: tauri::AppHandle,
    model_type: String,
    dataset_config: String,
    model_config: Option<String>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "model_type": model_type,
        "dataset_config": dataset_config,
        "model_config": model_config
    });

    let args = vec!["train_model".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Run backtest with Qlib
#[tauri::command]
pub async fn qlib_run_backtest(
    app: tauri::AppHandle,
    strategy_config: String,
    portfolio_config: String,
) -> Result<String, String> {
    let params = serde_json::json!({
        "strategy_config": strategy_config,
        "portfolio_config": portfolio_config
    });

    let args = vec!["run_backtest".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

/// Optimize portfolio weights
#[tauri::command]
pub async fn qlib_optimize_portfolio(
    app: tauri::AppHandle,
    predictions: String,
    method: Option<String>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "predictions": predictions,
        "method": method.unwrap_or_else(|| "mean_variance".to_string())
    });

    let args = vec!["optimize_portfolio".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/qlib_service.py", args)
}

// ============================================================================
// RD-AGENT COMMANDS
// ============================================================================

/// Initialize RD-Agent
#[tauri::command]
pub async fn rdagent_initialize(
    app: tauri::AppHandle,
    config: Option<String>,
) -> Result<String, String> {
    let args = if let Some(cfg) = config {
        vec!["initialize".to_string(), cfg]
    } else {
        vec!["initialize".to_string()]
    };

    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Check RD-Agent status and availability
#[tauri::command]
pub async fn rdagent_check_status(app: tauri::AppHandle) -> Result<String, String> {
    let args = vec!["check_status".to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Get RD-Agent capabilities
#[tauri::command]
pub async fn rdagent_get_capabilities(app: tauri::AppHandle) -> Result<String, String> {
    let args = vec!["get_capabilities".to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Start autonomous factor mining
#[tauri::command]
pub async fn rdagent_start_factor_mining(
    app: tauri::AppHandle,
    task_description: String,
    api_keys: String,
    target_market: Option<String>,
    budget: Option<f64>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "task_description": task_description,
        "api_keys": api_keys,
        "target_market": target_market.unwrap_or_else(|| "US".to_string()),
        "budget": budget.unwrap_or(10.0)
    });

    let args = vec!["start_factor_mining".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Get factor mining task status
#[tauri::command]
pub async fn rdagent_get_factor_mining_status(
    app: tauri::AppHandle,
    task_id: String,
) -> Result<String, String> {
    let args = vec!["get_factor_mining_status".to_string(), task_id];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Get discovered factors
#[tauri::command]
pub async fn rdagent_get_discovered_factors(
    app: tauri::AppHandle,
    task_id: String,
) -> Result<String, String> {
    let args = vec!["get_discovered_factors".to_string(), task_id];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Optimize model using RD-Agent
#[tauri::command]
pub async fn rdagent_optimize_model(
    app: tauri::AppHandle,
    model_type: String,
    base_config: String,
    optimization_target: Option<String>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "model_type": model_type,
        "base_config": base_config,
        "optimization_target": optimization_target.unwrap_or_else(|| "sharpe".to_string())
    });

    let args = vec!["optimize_model".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Analyze financial document
#[tauri::command]
pub async fn rdagent_analyze_document(
    app: tauri::AppHandle,
    document_type: String,
    document_path: String,
) -> Result<String, String> {
    let params = serde_json::json!({
        "document_type": document_type,
        "document_path": document_path
    });

    let args = vec!["analyze_document".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}

/// Run autonomous research
#[tauri::command]
pub async fn rdagent_run_autonomous_research(
    app: tauri::AppHandle,
    research_goal: String,
    api_keys: String,
    iterations: Option<i32>,
) -> Result<String, String> {
    let params = serde_json::json!({
        "research_goal": research_goal,
        "api_keys": api_keys,
        "iterations": iterations.unwrap_or(5)
    });

    let args = vec!["run_autonomous_research".to_string(), params.to_string()];
    python::execute_sync(&app, "ai_quant_lab/rd_agent_service.py", args)
}
