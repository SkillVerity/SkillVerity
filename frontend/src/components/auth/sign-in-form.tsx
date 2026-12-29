"use client";

import Link from "next/link";
import { useActionState } from "react";
import { signIn } from "@/lib/auth-actions";
import styles from "./auth.module.css";
import { Field, SubmitButton } from "./fields";

export function SignInForm() {
  const [state, action] = useActionState(signIn, {});
  return (
    <form action={action} className={styles.form} noValidate>
      {state.message && (
        <p className={styles.badNote} role="alert">
          {state.message}
        </p>
      )}
      <Field
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        defaultValue={state.values?.email}
        error={state.errors?.email}
      />
      <Field
        label="Password"
        name="password"
        type="password"
        autoComplete="current-password"
        error={state.errors?.password}
        aside={
          <Link href="/forgot-password" className={styles.link}>
            Forgot password?
          </Link>
        }
      />
      <SubmitButton>Sign in</SubmitButton>
    </form>
  );
}
