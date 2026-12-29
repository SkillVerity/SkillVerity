"use server";

import { isAuthApiError, isAuthWeakPasswordError } from "@supabase/supabase-js";
import { redirect } from "next/navigation";
import { api, ApiError, HOME, type Me } from "./api";
import { env } from "./env";
import { finishSignIn } from "./finish-sign-in";
import { clearNote, readNote, writeNote } from "./sign-up-cookie";
import { createSupabase } from "./supabase";

export type FormState = {
  message?: string;
  done?: string;
  errors?: Record<string, string>;
  /** What was typed, so a mistake never empties the form. Never holds a password. */
  values?: Record<string, string>;
};

const PASSWORD_LENGTH = 12;
const callbackUrl = () => `${env.siteUrl}/auth/callback`;

const field = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
};
const roleFrom = (form: FormData) => (field(form, "role") === "employer" ? "employer" : "student");
const isEmail = (value: string) => value.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

function checkPassword(password: string) {
  // Supabase stores passwords with bcrypt, which reads at most 72 bytes.
  if (password.length < PASSWORD_LENGTH) return `Use at least ${PASSWORD_LENGTH} characters.`;
  if (new TextEncoder().encode(password).length > 72) return "Use a shorter password, up to 72 characters.";
  return "";
}

function explain(error: unknown): string {
  if (isAuthWeakPasswordError(error)) return "That password is too easy to guess. Choose a different one.";
  if (isAuthApiError(error)) {
    switch (error.code) {
      case "over_email_send_rate_limit":
        return "Too many emails were sent just now. Wait a while, then try again.";
      case "over_request_rate_limit":
        return "Too many tries. Wait a few minutes, then try again.";
      case "email_address_not_authorized":
        return "We cannot send email to this address yet. SkillVerity is still being tested.";
      case "email_address_invalid":
        return "This email address cannot be used. Check it, or use a different one.";
      case "same_password":
        return "Choose a password that is different from your old one.";
      case "signup_disabled":
        return "New accounts are closed right now.";
    }
  }
  console.error("Sign-in service error:", error);
  return "Something went wrong on our side. Try again in a moment.";
}

/** From the homepage form: carry the name and email over to the sign-up page. */
export async function beginSignUp(form: FormData) {
  await writeNote({
    role: roleFrom(form),
    fullName: field(form, "full_name").trim().slice(0, 120),
    email: field(form, "email").trim().slice(0, 254),
  });
  redirect(roleFrom(form) === "employer" ? "/sign-up?for=company" : "/sign-up");
}

export async function signUp(_: FormState, form: FormData): Promise<FormState> {
  const role = roleFrom(form);
  const fullName = field(form, "full_name").trim();
  const email = field(form, "email").trim();
  const password = field(form, "password");
  const values = { full_name: fullName, email };

  const errors: Record<string, string> = {};
  if (!fullName || fullName.length > 120) errors.full_name = "Enter your name.";
  if (!isEmail(email)) errors.email = `Enter your email, like name@${role === "employer" ? "company" : "example"}.com.`;
  const passwordError = checkPassword(password);
  if (passwordError) errors.password = passwordError;
  if (Object.keys(errors).length) return { errors, values };

  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    options: { data: { role, full_name: fullName }, emailRedirectTo: callbackUrl() },
  });
  if (isAuthWeakPasswordError(error)) return { errors: { password: explain(error) }, values };
  // An email that already has an account gets the same next page, so nobody can test addresses here.
  const alreadyExists = isAuthApiError(error) && (error.code === "user_already_exists" || error.code === "email_exists");
  if (error && !alreadyExists) return { message: explain(error), values };
  // Supabase signs people in at once while its "Confirm email" setting is off.
  if (data.session && data.user) redirect(await finishSignIn(data.user));
  await writeNote({ role, fullName, email });
  redirect("/check-email");
}

export async function signIn(_: FormState, form: FormData): Promise<FormState> {
  const email = field(form, "email").trim();
  const password = field(form, "password");
  const errors: Record<string, string> = {};
  if (!isEmail(email)) errors.email = "Enter your email, like name@example.com.";
  if (!password) errors.password = "Enter your password.";
  if (Object.keys(errors).length) return { errors, values: { email } };

  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) {
    if (isAuthApiError(error) && error.code === "email_not_confirmed") {
      await writeNote({ ...(await readNote()), email });
      redirect("/check-email");
    }
    if (isAuthApiError(error) && error.code === "invalid_credentials") {
      return { message: "That email and password do not match. Try again, or reset your password.", values: { email } };
    }
    return { message: explain(error), values: { email } };
  }
  redirect(await finishSignIn(data.user));
}

export async function signOut() {
  const supabase = await createSupabase();
  await supabase.auth.signOut({ scope: "local" });
  await clearNote();
  redirect("/sign-in");
}

export async function confirmCode(_: FormState, form: FormData): Promise<FormState> {
  const { email } = await readNote();
  if (!email) redirect("/sign-in");
  const token = field(form, "code").replace(/\s/g, "");
  if (!/^\d{6}$/.test(token)) return { errors: { code: "Enter the 6 digits from the email." } };

  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.verifyOtp({ email, token, type: "email" });
  if (error || !data.user) {
    if (isAuthApiError(error) && error.code !== "otp_expired") return { message: explain(error) };
    return { errors: { code: "That code is wrong or too old. Try again, or ask for a new one." } };
  }
  redirect(await finishSignIn(data.user));
}

export async function resendConfirmation(): Promise<FormState> {
  const { email } = await readNote();
  if (!email) redirect("/sign-up");
  const supabase = await createSupabase();
  const { error } = await supabase.auth.resend({
    type: "signup",
    email,
    options: { emailRedirectTo: callbackUrl() },
  });
  return error ? { message: explain(error) } : { done: "Sent again." };
}

export async function sendPasswordReset(_: FormState, form: FormData): Promise<FormState> {
  const email = field(form, "email").trim();
  if (!isEmail(email)) return { errors: { email: "Enter your email, like name@example.com." }, values: { email } };
  const supabase = await createSupabase();
  const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: callbackUrl() });
  if (error) return { message: explain(error), values: { email } };
  await writeNote({ email, resetPassword: true });
  return { done: `If ${email} has an account, a reset link is on its way. Open it in this browser.`, values: { email } };
}

export async function saveNewPassword(_: FormState, form: FormData): Promise<FormState> {
  if (!(await readNote()).resetPassword) redirect("/forgot-password");
  const password = field(form, "password");
  const passwordError = checkPassword(password);
  if (passwordError) return { errors: { password: passwordError } };
  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.updateUser({ password });
  if (error) return { message: explain(error) };
  await supabase.auth.signOut({ scope: "others" });
  redirect(await finishSignIn(data.user));
}

export async function continueWith(form: FormData) {
  const provider = field(form, "provider") === "google" ? "google" : "github";
  const role = field(form, "role");
  if (role === "student" || role === "employer") await writeNote({ role });
  else await clearNote();

  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.signInWithOAuth({
    provider,
    options: { redirectTo: callbackUrl(), skipBrowserRedirect: true },
  });
  if (error || !data.url) redirect("/sign-in?notice=failed");
  redirect(data.url);
}

/** For someone who signed in without choosing how they will use SkillVerity. */
export async function chooseRole(_: FormState, form: FormData): Promise<FormState> {
  const fullName = field(form, "full_name").trim();
  if (!fullName || fullName.length > 120) return { errors: { full_name: "Enter your name." }, values: { full_name: fullName } };
  let me: Me;
  try {
    me = await api<Me>("/me", { method: "POST", json: { role: roleFrom(form), full_name: fullName } });
  } catch (error) {
    if (error instanceof ApiError) return { message: error.message, values: { full_name: fullName } };
    throw error;
  }
  await clearNote();
  redirect(me.role ? HOME[me.role] : "/welcome");
}
