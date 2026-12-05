import { apiRequest } from "./apiClient";
import type {
  ForgotPasswordResponse,
  LoginPayload,
  RegisterPayload,
  ResetPasswordConfirmResponse,
  ResetPasswordValidateResponse,
  TokenResponse,
  UserPublic,
} from "../types/api";

export const authService = {
  login(payload: LoginPayload): Promise<TokenResponse> {
    return apiRequest<TokenResponse>("/auth/login", {
      method: "POST",
      body: payload,
      skipAuth: true,
    });
  },

  register(payload: RegisterPayload): Promise<TokenResponse> {
    return apiRequest<TokenResponse>("/auth/register", {
      method: "POST",
      body: payload,
      skipAuth: true,
    });
  },

  getMe(): Promise<UserPublic> {
    return apiRequest<UserPublic>("/auth/me");
  },

  forgotPassword(email: string): Promise<ForgotPasswordResponse> {
    return apiRequest<ForgotPasswordResponse>("/auth/forgot-password", {
      method: "POST",
      body: { email },
      skipAuth: true,
    });
  },

  validateResetToken(token: string): Promise<ResetPasswordValidateResponse> {
    return apiRequest<ResetPasswordValidateResponse>(
      `/auth/reset-password/validate?token=${encodeURIComponent(token)}`,
      { skipAuth: true }
    );
  },

  confirmPasswordReset(
    token: string,
    newPassword: string
  ): Promise<ResetPasswordConfirmResponse> {
    return apiRequest<ResetPasswordConfirmResponse>("/auth/reset-password", {
      method: "POST",
      body: { token, new_password: newPassword },
      skipAuth: true,
    });
  },
};
