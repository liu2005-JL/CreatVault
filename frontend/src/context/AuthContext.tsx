import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { authApi, usersApi } from '../api/client';
import type { User, LoginRequest, RegisterRequest } from '../types';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      setIsLoading(false);
      return;
    }
    usersApi
      .getMe()
      .then(({ data }) => setUser(data))
      .catch(() => {
        // token 无效时清空存储
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  // 监听 token 刷新失败事件（由 axios 拦截器发出）
  useEffect(() => {
    const handleForcedLogout = () => {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
    };
    window.addEventListener('auth:logged_out', handleForcedLogout);
    return () => window.removeEventListener('auth:logged_out', handleForcedLogout);
  }, []);

  const login = useCallback(async (credentials: LoginRequest) => {
    // 先清空旧 token，防止干扰新登录请求
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');

    const { data } = await authApi.login(credentials);

    // 先存 token，再获取用户信息
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);

    try {
      const userRes = await usersApi.getMe();
      setUser(userRes.data);
    } catch {
      // getMe 失败：清空 token 并抛出错误让调用方处理
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      throw new Error('登录成功但获取用户信息失败，请重试');
    }
  }, []);

  const register = useCallback(async (form: RegisterRequest) => {
    await authApi.register(form);
  }, []);

  const logout = useCallback(async () => {
    const token = localStorage.getItem('access_token');
    const refreshToken = localStorage.getItem('refresh_token');
    // 先清空本地状态，再调用 API（即使 API 失败也要清空）
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
    try {
      if (token) await authApi.logout(token, refreshToken);
    } catch {
      // 忽略登出接口错误
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
