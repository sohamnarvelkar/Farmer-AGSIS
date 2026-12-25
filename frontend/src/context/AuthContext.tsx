import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { api } from '../services/api';

interface User {
  id: string;
  email: string;
  full_name?: string;
  is_admin: boolean;
  is_demo: boolean;
  preferred_language: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<User>;
  loginAdmin: (email: string, password: string, rememberMe?: boolean) => Promise<User>;
  register: (email: string, password: string, fullName?: string) => Promise<User>;
  registerAdmin: (email: string, password: string, fullName?: string) => Promise<User>;
  loginDemo: (role?: 'citizen' | 'admin') => Promise<User>;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('agsis_token'));
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (token) {
      api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUser();
    } else {
      setIsLoading(false);
    }
  }, [token]);

  const fetchUser = async () => {
    try {
      const response = await api.get('/auth/me');
      setUser(response.data);
    } catch {
      logout();
    } finally {
      setIsLoading(false);
    }
  };

  const applyAuthSession = (data: any): User => {
    const { access_token, user_id, ...rest } = data;
    const normalizedUser: User = {
      id: rest.id || user_id,
      email: rest.email,
      full_name: rest.full_name,
      is_admin: !!rest.is_admin,
      is_demo: !!rest.is_demo,
      preferred_language: rest.preferred_language || 'en',
    };
    localStorage.setItem('agsis_token', access_token);
    api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
    setUser(normalizedUser);
    setToken(access_token);
    setIsLoading(false);
    return normalizedUser;
  };

  const login = async (email: string, password: string, rememberMe = false) => {
    const response = await api.post('/auth/login', { email, password, remember_me: rememberMe });
    return applyAuthSession(response.data);
  };

  const loginAdmin = async (email: string, password: string, rememberMe = false) => {
    const response = await api.post('/auth/admin/login', { email, password, remember_me: rememberMe });
    return applyAuthSession(response.data);
  };

  const register = async (email: string, password: string, fullName?: string) => {
    const response = await api.post('/auth/register', { email, password, full_name: fullName });
    return applyAuthSession(response.data);
  };

  const registerAdmin = async (email: string, password: string, fullName?: string) => {
    const response = await api.post('/auth/admin/register', { email, password, full_name: fullName });
    return applyAuthSession(response.data);
  };

  const loginDemo = async (role: 'citizen' | 'admin' = 'citizen') => {
    const response = await api.post('/auth/demo', { role });
    return applyAuthSession(response.data);
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('agsis_token');
    delete api.defaults.headers.common['Authorization'];
  };

  return (
    <AuthContext.Provider value={{
      user, token, isLoading,
      login, loginAdmin, register, registerAdmin, loginDemo, logout,
      isAuthenticated: !!user,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
