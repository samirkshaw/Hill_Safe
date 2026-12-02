/** Backend-backed authentication for PENELOPE.
 * Client-side profile storage is presentation-only; API authorization always uses
 * the signed backend access token and database role.
 */
export interface AuthUser {
  uid: string;
  email?: string;
  phoneNumber?: string;
  displayName: string;
  role: "citizen" | "tourist" | "authority" | "responder" | "ngo" | "admin";
  org?: string;
  accessToken?: string;
  authProvider: "firebase_email" | "firebase_google" | "firebase_phone" | "demo_seed";
}

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const AUTH_STORAGE_KEY = "penelope_auth_user";

export function getStoredUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const user = JSON.parse(raw) as AuthUser;
    if (!user?.uid || !user?.accessToken || !user?.role) return null;
    return user;
  } catch {
    return null;
  }
}

export function isTripamAdmin(user: AuthUser | null): boolean {
  return user?.role === "admin";
}

export function storeUser(user: AuthUser | null) {
  if (typeof window === "undefined") return;
  if (user) localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
  else localStorage.removeItem(AUTH_STORAGE_KEY);
}

function displayNameFromEmail(email: string): string {
  const part = email.split("@")[0].replace(/[._0-9]/g, " ").trim();
  return part ? part.split(" ").filter(Boolean).map(w => w[0].toUpperCase() + w.slice(1)).join(" ") : "Community Member";
}

function toAuthUser(data: any): AuthUser {
  if (!data?.access_token || !data?.user?.id || !data?.user?.role) {
    throw new Error("The authentication server returned an invalid session.");
  }
  const user: AuthUser = {
    uid: data.user.id,
    email: data.user.email,
    displayName: data.user.name || displayNameFromEmail(data.user.email || ""),
    role: data.user.role,
    org: data.user.org || undefined,
    accessToken: data.access_token,
    authProvider: "firebase_email",
  };
  storeUser(user);
  return user;
}

async function postAuth(path: string, body: Record<string, unknown>) {
  const response = await fetch(`${BACKEND_URL}/api/v1/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Authentication failed. Check your credentials and try again.");
  return data;
}

export async function signInWithEmail(email: string, pass: string): Promise<AuthUser> {
  if (!pass.trim()) throw new Error("Password is required.");
  const data = await postAuth("login", { email: email.trim().toLowerCase(), password: pass });
  return toAuthUser(data);
}

export async function signUpWithEmail(email: string, pass: string, name: string, _role: AuthUser["role"] = "citizen"): Promise<AuthUser> {
  if (!pass || pass.length < 12) throw new Error("Use a password with at least 12 characters.");
  const data = await postAuth("register", { email: email.trim().toLowerCase(), password: pass, name: name.trim() });
  return toAuthUser(data);
}

export async function signInWithGoogle(_emailHint?: string): Promise<AuthUser> {
  throw new Error("Google sign-in is disabled until a real Firebase OAuth flow is configured. Email/password sign-in remains available.");
}

export async function sendPhoneOtp(_phoneNumber: string): Promise<{ sessionInfo: string; message: string }> {
  throw new Error("Phone OTP is disabled until Firebase Phone Authentication is configured.");
}

export async function verifyPhoneOtp(_sessionInfo: string, _otpCode: string, _phoneNumber: string, _name?: string): Promise<AuthUser> {
  throw new Error("Phone OTP is disabled until Firebase Phone Authentication is configured.");
}

export async function signOutUser(): Promise<void> {
  try {
    await fetch(`${BACKEND_URL}/api/v1/auth/logout`, { method: "POST", credentials: "include" });
  } finally {
    storeUser(null);
  }
}
