import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import api from "../../services/api";
import type { AuthUser, LoginResponse } from "../../types/auth";
import { TOKEN_KEY } from "./token";

type AuthContextValue = {
  user: AuthUser | null;
  ready: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) {
      setReady(true);
      return;
    }

    const controller = new AbortController();
    api
      .get<AuthUser>("/api/auth/me/", { signal: controller.signal })
      .then((response) => setUser(response.data))
      .catch(() => {
        if (controller.signal.aborted) {
          return;
        }
        localStorage.removeItem(TOKEN_KEY);
        setUser(null);
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setReady(true);
        }
      });

    return () => controller.abort();
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      ready,
      async login(username: string, password: string) {
        const response = await api.post<LoginResponse>("/api/auth/login/", {
          username,
          password,
        });
        localStorage.setItem(TOKEN_KEY, response.data.token);
        setUser(response.data.user);
      },
      async logout() {
        try {
          await api.post("/api/auth/logout/");
        } finally {
          localStorage.removeItem(TOKEN_KEY);
          setUser(null);
        }
      },
    }),
    [ready, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return value;
}
