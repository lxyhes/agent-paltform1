// Yahoo Finance data commands
use crate::python_pool;

/// Execute Yahoo Finance Python script command via subprocess
/// Uses process pool to limit concurrent Python processes and prevent memory exhaustion
#[tauri::command]
pub async fn execute_yfinance_command(
    app: tauri::AppHandle,
    command: String,
    args: Vec<String>,
) -> Result<String, String> {
    // Build command arguments
    let mut cmd_args = vec![command.clone()];
    cmd_args.extend(args.clone());

    eprintln!("[RUST] execute_yfinance_command: command={}, args={:?}", command, args);

    // Execute Python script via process pool (limits concurrent processes)
    let result = python_pool::execute_pooled(&app, "yfinance_data.py", cmd_args).await;

    match &result {
        Ok(output) => eprintln!("[RUST] yfinance output (first 500 chars): {}", &output.chars().take(500).collect::<String>()),
        Err(e) => eprintln!("[RUST] yfinance error: {}", e),
    }

    result
}
