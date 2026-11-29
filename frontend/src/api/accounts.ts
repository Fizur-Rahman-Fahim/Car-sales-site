import { api } from "./client";
import type { User } from "./types";

export interface RegisterInput {
  email: string;
  full_name: string;
  phone?: string;
  password: string;
}

export interface LoginInput {
  email: string;
  password: string;
}

export async function getCurrentUser(): Promise<User> {
  const response = await api.get<User>("/users/me");
  return response.data;
}

export async function login(input: LoginInput): Promise<User> {
  const response = await api.post<User>("/auth/login", input);
  return response.data;
}

export async function loginWithGoogle(idToken: string): Promise<User> {
  const response = await api.post<User>("/auth/google", { id_token: idToken });
  return response.data;
}

export async function register(input: RegisterInput): Promise<User> {
  const response = await api.post<User>("/auth/register", input);
  return response.data;
}

export async function logout(): Promise<void> {
  await api.post("/auth/logout");
}

export async function verifyEmail(token: string): Promise<void> {
  await api.post("/auth/verify-email", { token });
}

export async function requestPasswordReset(email: string): Promise<void> {
  await api.post("/auth/password-reset", { email });
}

export async function confirmPasswordReset(
  token: string,
  newPassword: string,
): Promise<void> {
  await api.post("/auth/password-reset/confirm", {
    token,
    new_password: newPassword,
  });
}

export async function changePassword(input: {
  current_password: string;
  new_password: string;
}): Promise<void> {
  await api.post("/users/me/change-password", input);
}

export async function updateProfile(input: {
  full_name: string;
  phone: string;
  profile: {
    address: string;
    city: string;
    bio: string;
  };
}): Promise<User> {
  const response = await api.patch<User>("/users/me", input);
  return response.data;
}

export async function uploadAvatar(file: File): Promise<User> {
  const form = new FormData();
  form.append("profile.avatar", file);
  const response = await api.patch<User>("/users/me", form);
  return response.data;
}
