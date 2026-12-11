"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  bffApi,
  BffApiError,
  type BffSessionResponse,
} from "@/lib/bff-client";

interface AuthContextValue {
  status: "loading" | "authenticated" | "unauthenticated";
  session: BffSessionResponse | null;
  refresh: () => Promise<void>;
  login: (email: string, password: string) => Promise<BffSessionResponse>;
  logout: () => Promise<void>;
  switchCompany: (companyId: number) => Promise<void>;
  switchTenant: (tenantId: string) => Promise<void>;
  hasPermission: (perm: string) => boolean;
  isModuleEntitled: (moduleId: string) => boolean | null;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<
    "loading" | "authenticated" | "unauthenticated"
  >("loading");
  const [session, setSession] = useState<BffSessionResponse | null>(null);

  const refresh = useCallback(async () => {
    try {
      const data = await bffApi.me();
      setSession(data);
      setStatus("authenticated");
    } catch (err) {
      if (err instanceof BffApiError && err.status === 401) {
        setSession(null);
        setStatus("unauthenticated");
      } else {
        setSession(null);
        setStatus("unauthenticated");
      }
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    bffApi
      .me()
      .then((data) => {
        if (!cancelled) {
          setSession(data);
          setStatus("authenticated");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setSession(null);
          setStatus("unauthenticated");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const data = await bffApi.login(email, password);
    setSession(data);
    setStatus("authenticated");
    return data;
  }, []);

  const logout = useCallback(async () => {
    try {
      await bffApi.logout();
    } finally {
      setSession(null);
      setStatus("unauthenticated");
    }
  }, []);

  const switchCompany = useCallback(
    async (companyId: number) => {
      await bffApi.switchCompany(companyId);
      await refresh();
    },
    [refresh]
  );

  const switchTenant = useCallback(
    async (tenantId: string) => {
      await bffApi.switchTenant(tenantId);
      await refresh();
    },
    [refresh]
  );

  const hasPermission = useCallback(
    (perm: string) => {
      if (!session) return false;
      return session.user.permissions.includes(perm);
    },
    [session]
  );

  const isModuleEntitled = useCallback(
    (moduleId: string): boolean | null => {
      if (!session || !session.entitled_modules) return null;
      return session.entitled_modules.includes(moduleId);
    },
    [session]
  );

  return (
    <AuthContext.Provider
      value={{
        status,
        session,
        refresh,
        login,
        logout,
        switchCompany,
        switchTenant,
        hasPermission,
        isModuleEntitled,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
