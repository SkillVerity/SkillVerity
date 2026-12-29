"use client";

import { useActionState } from "react";
import { signUp } from "@/lib/auth-actions";
import styles from "./auth.module.css";
import { Field, PASSWORD_HINT, SubmitButton } from "./fields";

type Props = { role: "student" | "employer"; fullName?: string; email?: string };

export function SignUpForm({ role, fullName, email }: Props) {
  const [state, action] = useActionState(signUp, { values: { full_name: fullName ?? "", email: email ?? "" } });
  const employer = role === "employer";
  return (
    <form action={action} className={styles.form} noValidate>
      {state.message && (
        <p className={styles.badNote} role="alert">
          {state.message}
        </p>
      )}
      <input type="hidden" name="role" value={role} />
      <div className={styles.pair}>
        <Field
          label="Your name"
          name="full_name"
          autoComplete="name"
          maxLength={120}
          defaultValue={state.values?.full_name}
          error={state.errors?.full_name}
        />
        <Field
          label={employer ? "Work email" : "Email"}
          name="email"
          type="email"
          autoComplete="email"
          defaultValue={state.values?.email}
          error={state.errors?.email}
        />
      </div>
      <Field
        label="Password"
        name="password"
        type="password"
        autoComplete="new-password"
        hint={PASSWORD_HINT}
        error={state.errors?.password}
      />
      <SubmitButton>{employer ? "Create company account" : "Create my account"}</SubmitButton>
    </form>
  );
}
