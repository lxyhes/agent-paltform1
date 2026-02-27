// Local Authentication API using Tauri backend
// No external server required - uses Rust backend directly

import { invoke } from '@tauri-apps/api/core';

// Request Types
interface RegisterRequest {
  username: string;
  email: string;
  password: string;
  phone?: string | null;
  country?: string | null;
  country_code?: string | null;
}

interface LoginRequest {
  email: string;
  password: string;
}

// Response Types
interface UserResponse {
  id: string;
  username: string;
  email: string;
  account_type: string;
  credit_balance: number;
}

interface AuthResponse {
  success: boolean;
  api_key?: string;
  user?: UserResponse;
  error?: string;
}

// Local Auth API Service
export class LocalAuthApiService {
  // Register user
  static async register(request: RegisterRequest): Promise<AuthResponse> {
    try {
      const response = await invoke<AuthResponse>('local_register', { request });
      return response;
    } catch (error) {
      console.error('Local register error:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Registration failed'
      };
    }
  }

  // Login user
  static async login(request: LoginRequest): Promise<AuthResponse> {
    try {
      const response = await invoke<AuthResponse>('local_login', { request });
      return response;
    } catch (error) {
      console.error('Local login error:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Login failed'
      };
    }
  }

  // Get user profile
  static async getUserProfile(apiKey: string): Promise<UserResponse | null> {
    try {
      const response = await invoke<UserResponse | null>('local_get_user_profile', { apiKey });
      return response;
    } catch (error) {
      console.error('Get user profile error:', error);
      return null;
    }
  }

  // Check auth status
  static async checkAuthStatus(apiKey: string): Promise<boolean> {
    try {
      const response = await invoke<boolean>('local_check_auth_status', { apiKey });
      return response;
    } catch (error) {
      console.error('Check auth status error:', error);
      return false;
    }
  }
}

export default LocalAuthApiService;
