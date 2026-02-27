// Local authentication commands for Tauri backend
// Provides user registration and login with SQLite persistence

use crate::database::pool::get_db;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

// User data structure (database model)
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct User {
    pub id: String,
    pub username: String,
    pub email: String,
    pub password_hash: String, // In production, use proper hashing
    pub phone: Option<String>,
    pub country: Option<String>,
    pub country_code: Option<String>,
    pub account_type: String,
    pub credit_balance: i64,
    pub is_verified: bool,
    pub mfa_enabled: bool,
    pub created_at: String,
    pub updated_at: String,
}

// Session data structure (database model)
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Session {
    pub api_key: String,
    pub user_id: String,
    pub device_id: Option<String>,
    pub created_at: String,
    pub last_accessed: String,
}

// Request/Response types
#[derive(Debug, Deserialize)]
pub struct RegisterRequest {
    pub username: String,
    pub email: String,
    pub password: String,
    pub phone: Option<String>,
    pub country: Option<String>,
    pub country_code: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct LoginRequest {
    pub email: String,
    pub password: String,
}

#[derive(Debug, Serialize)]
pub struct AuthResponse {
    pub success: bool,
    pub api_key: Option<String>,
    pub user: Option<UserResponse>,
    pub error: Option<String>,
}

#[derive(Debug, Serialize)]
pub struct UserResponse {
    pub id: String,
    pub username: String,
    pub email: String,
    pub account_type: String,
    pub credit_balance: i64,
}

// Simple password hash (in production, use bcrypt or similar)
fn hash_password(password: &str) -> String {
    format!("{:x}", md5::compute(password))
}

fn verify_password(password: &str, hash: &str) -> bool {
    hash_password(password) == hash
}

// Helper function to get database connection
fn get_conn() -> Result<r2d2::PooledConnection<r2d2_sqlite::SqliteConnectionManager>, String> {
    get_db().map_err(|e| format!("Failed to get database connection: {}", e))
}

#[tauri::command]
pub fn local_register(
    request: RegisterRequest,
) -> Result<AuthResponse, String> {
    let conn = get_conn()?;

    // Check if user already exists
    let existing_user: Option<String> = conn
        .query_row(
            "SELECT id FROM users WHERE email = ?1",
            [&request.email],
            |row| row.get(0),
        )
        .ok();

    if existing_user.is_some() {
        return Ok(AuthResponse {
            success: false,
            api_key: None,
            user: None,
            error: Some("User with this email already exists".to_string()),
        });
    }

    // Create new user
    let user_id = Uuid::new_v4().to_string();
    let api_key = Uuid::new_v4().to_string();
    let now = chrono::Utc::now().to_rfc3339();

    // Insert user into database
    conn.execute(
        "INSERT INTO users (id, username, email, password_hash, phone, country, country_code, account_type, credit_balance, is_verified, mfa_enabled, created_at, updated_at)
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13)",
        [
            &user_id,
            &request.username,
            &request.email,
            &hash_password(&request.password),
            &request.phone.unwrap_or_default(),
            &request.country.unwrap_or_default(),
            &request.country_code.unwrap_or_default(),
            "free",
            "0", // credit_balance
            "0", // is_verified
            "0", // mfa_enabled
            &now,
            &now,
        ],
    ).map_err(|e| format!("Failed to insert user: {}", e))?;

    // Create session
    conn.execute(
        "INSERT INTO user_sessions (api_key, user_id, device_id, created_at, last_accessed)
         VALUES (?1, ?2, ?3, ?4, ?5)",
        [
            &api_key,
            &user_id,
            "", // device_id - can be added later
            &now,
            &now,
        ],
    ).map_err(|e| format!("Failed to create session: {}", e))?;

    println!("[LocalAuth] User registered: {} ({})", request.username, request.email);

    Ok(AuthResponse {
        success: true,
        api_key: Some(api_key),
        user: Some(UserResponse {
            id: user_id,
            username: request.username,
            email: request.email,
            account_type: "free".to_string(),
            credit_balance: 0,
        }),
        error: None,
    })
}

#[tauri::command]
pub fn local_login(
    request: LoginRequest,
) -> Result<AuthResponse, String> {
    let conn = get_conn()?;

    // Find user by email
    let user: Result<User, rusqlite::Error> = conn.query_row(
        "SELECT id, username, email, password_hash, phone, country, country_code, account_type, credit_balance, is_verified, mfa_enabled, created_at, updated_at
         FROM users WHERE email = ?1",
        [&request.email],
        |row| {
            Ok(User {
                id: row.get(0)?,
                username: row.get(1)?,
                email: row.get(2)?,
                password_hash: row.get(3)?,
                phone: row.get(4)?,
                country: row.get(5)?,
                country_code: row.get(6)?,
                account_type: row.get(7)?,
                credit_balance: row.get(8)?,
                is_verified: row.get(9)?,
                mfa_enabled: row.get(10)?,
                created_at: row.get(11)?,
                updated_at: row.get(12)?,
            })
        },
    );

    let user = match user {
        Ok(u) => u,
        Err(_) => {
            return Ok(AuthResponse {
                success: false,
                api_key: None,
                user: None,
                error: Some("Invalid email or password".to_string()),
            });
        }
    };

    // Verify password
    if !verify_password(&request.password, &user.password_hash) {
        return Ok(AuthResponse {
            success: false,
            api_key: None,
            user: None,
            error: Some("Invalid email or password".to_string()),
        });
    }

    // Create new session
    let api_key = Uuid::new_v4().to_string();
    let now = chrono::Utc::now().to_rfc3339();

    conn.execute(
        "INSERT INTO user_sessions (api_key, user_id, device_id, created_at, last_accessed)
         VALUES (?1, ?2, ?3, ?4, ?5)",
        [
            &api_key,
            &user.id,
            "", // device_id
            &now,
            &now,
        ],
    ).map_err(|e| format!("Failed to create session: {}", e))?;

    println!("[LocalAuth] User logged in: {} ({})", user.username, user.email);

    Ok(AuthResponse {
        success: true,
        api_key: Some(api_key),
        user: Some(UserResponse {
            id: user.id.clone(),
            username: user.username.clone(),
            email: user.email.clone(),
            account_type: user.account_type.clone(),
            credit_balance: user.credit_balance,
        }),
        error: None,
    })
}

#[tauri::command]
pub fn local_get_user_profile(
    api_key: String,
) -> Result<Option<UserResponse>, String> {
    let conn = get_conn()?;

    // Find session by API key
    let user_id: Result<String, rusqlite::Error> = conn.query_row(
        "SELECT user_id FROM user_sessions WHERE api_key = ?1",
        [&api_key],
        |row| row.get(0),
    );

    let user_id = match user_id {
        Ok(id) => id,
        Err(_) => return Ok(None),
    };

    // Find user by ID
    let user: Result<UserResponse, rusqlite::Error> = conn.query_row(
        "SELECT id, username, email, account_type, credit_balance FROM users WHERE id = ?1",
        [&user_id],
        |row| {
            Ok(UserResponse {
                id: row.get(0)?,
                username: row.get(1)?,
                email: row.get(2)?,
                account_type: row.get(3)?,
                credit_balance: row.get(4)?,
            })
        },
    );

    Ok(user.ok())
}

#[tauri::command]
pub fn local_check_auth_status(
    api_key: String,
) -> Result<bool, String> {
    let conn = get_conn()?;

    let exists: Result<i32, rusqlite::Error> = conn.query_row(
        "SELECT COUNT(*) FROM user_sessions WHERE api_key = ?1",
        [&api_key],
        |row| row.get(0),
    );

    Ok(exists.unwrap_or(0) > 0)
}
