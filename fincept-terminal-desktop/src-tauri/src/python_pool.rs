// Python Process Pool - Limits concurrent Python process execution
// Prevents memory exhaustion from multiple simultaneous yfinance imports

use std::collections::VecDeque;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{Mutex, Semaphore, oneshot};
use tauri::AppHandle;

/// Maximum concurrent Python processes to prevent memory exhaustion
const MAX_CONCURRENT_PYTHON_PROCESSES: usize = 2;

/// Request to execute a Python script
struct PythonRequest {
    script: String,
    args: Vec<String>,
    response_tx: oneshot::Sender<Result<String, String>>,
}

/// Global Python process pool state
pub struct PythonProcessPool {
    semaphore: Arc<Semaphore>,
    queue: Arc<Mutex<VecDeque<PythonRequest>>>,
}

impl PythonProcessPool {
    /// Create a new process pool
    pub fn new() -> Self {
        Self {
            semaphore: Arc::new(Semaphore::new(MAX_CONCURRENT_PYTHON_PROCESSES)),
            queue: Arc::new(Mutex::new(VecDeque::new())),
        }
    }

    /// Execute a Python script through the pool (async)
    pub async fn execute(
        &self,
        app: &AppHandle,
        script: &str,
        args: Vec<String>,
    ) -> Result<String, String> {
        let (tx, rx) = oneshot::channel();
        let request = PythonRequest {
            script: script.to_string(),
            args,
            response_tx: tx,
        };

        // Add to queue
        {
            let mut queue = self.queue.lock().await;
            queue.push_back(request);
        }

        // Process queue
        self.process_queue(app).await;

        // Wait for result
        rx.await.map_err(|_| "Channel closed".to_string())?
    }

    /// Process queued requests
    async fn process_queue(&self, app: &AppHandle) {
        let app = app.clone();
        let semaphore = self.semaphore.clone();
        let queue = self.queue.clone();

        tokio::spawn(async move {
            loop {
                // Try to acquire permit
                let permit = match semaphore.clone().try_acquire_owned() {
                    Ok(p) => p,
                    Err(_) => {
                        // No permit available, wait a bit and retry
                        tokio::time::sleep(Duration::from_millis(100)).await;
                        continue;
                    }
                };

                // Get next request from queue
                let request = {
                    let mut q = queue.lock().await;
                    q.pop_front()
                };

                match request {
                    Some(req) => {
                        let app_clone = app.clone();
                        // Execute in background task
                        tokio::spawn(async move {
                            let result = execute_python_internal(&app_clone, &req.script, req.args).await;
                            let _ = req.response_tx.send(result);
                            // Permit is dropped here, releasing the slot
                            drop(permit);
                        });
                    }
                    None => {
                        // No more requests, release permit
                        drop(permit);
                        break;
                    }
                }
            }
        });
    }
}

/// Internal function to execute Python script
async fn execute_python_internal(
    app: &AppHandle,
    script: &str,
    args: Vec<String>,
) -> Result<String, String> {
    // Use the existing python module's execute function
    crate::python::execute(app, script, args).await
}

/// Global singleton instance
use once_cell::sync::Lazy;
static PYTHON_POOL: Lazy<PythonProcessPool> = Lazy::new(PythonProcessPool::new);

/// Execute Python script through the global pool (recommended API)
pub async fn execute_pooled(
    app: &AppHandle,
    script: &str,
    args: Vec<String>,
) -> Result<String, String> {
    PYTHON_POOL.execute(app, script, args).await
}

/// Execute Python script synchronously through the pool (blocks with timeout)
pub fn execute_pooled_sync(
    app: &AppHandle,
    script: &str,
    args: Vec<String>,
) -> Result<String, String> {
    // For sync execution, we still need to limit concurrency
    // Use a blocking approach with the existing sync function but with semaphore protection
    let rt = tokio::runtime::Handle::try_current();

    match rt {
        Ok(handle) => {
            // We're in async context, block on the pooled execution
            handle.block_on(async {
                // Simple semaphore-based limiting for sync calls
                let _permit = PYTHON_POOL.semaphore.acquire().await.map_err(|e| format!("Semaphore error: {}", e))?;
                crate::python::execute_sync(app, script, args)
            })
        }
        Err(_) => {
            // Not in async context, use direct execution with a simple lock
            // This shouldn't happen in normal Tauri usage
            crate::python::execute_sync(app, script, args)
        }
    }
}

/// Get pool statistics for debugging
pub async fn get_pool_stats() -> (usize, usize) {
    let queue_len = PYTHON_POOL.queue.lock().await.len();
    let available_permits = PYTHON_POOL.semaphore.available_permits();
    (queue_len, available_permits)
}
