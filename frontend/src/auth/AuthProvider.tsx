import axios from "axios";
import {
  createContext,
  useContext,
  useEffect,
  type ReactNode,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import {
  AUTH_EXPIRED_EVENT,
} from "../api/client";
import { getCurrentUser } from "../api/accounts";
import type { User } from "../api/types";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  hasError: boolean;
  retry: () => void;
  setUser: (user: User | null) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const CURRENT_USER_KEY = ["currentUser"];

async function loadCurrentUser(): Promise<User | null> {
  try {
    return await getCurrentUser();
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      return null;
    }
    throw error;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const currentUser = useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: loadCurrentUser,
    retry: false,
    staleTime: 60_000,
  });

  useEffect(() => {
    const handleExpired = () => {
      queryClient.setQueryData<User | null>(CURRENT_USER_KEY, null);
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, handleExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, handleExpired);
  }, [queryClient]);

  const value: AuthContextValue = {
    user: currentUser.data ?? null,
    isLoading: currentUser.isPending,
    hasError: currentUser.isError,
    retry: () => void currentUser.refetch(),
    setUser: (user) => {
      queryClient.setQueryData(CURRENT_USER_KEY, user);
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }
  return context;
}
