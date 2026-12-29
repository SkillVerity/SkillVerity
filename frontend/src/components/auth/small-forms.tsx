"use client";

import { useActionState, useState } from "react";
import { chooseRole, confirmCode, resendConfirmation, saveNewPassword, sendPasswordReset } from "@/lib/auth-actions";
import styles from "./auth.module.css";
import { Field, PASSWORD_HINT, SubmitButton } from "./fields";

function Problem({ message }: { message?: string }) {
  return message ? (
    <p className={styles.badNote} role="alert">
      {message}
    </p>
  ) : null;
}

export function CodeForm() {
  const [state, action] = useActionState(confirmCode, {});
  return (
    <form action={action} className={styles.form} noValidate>
      <Problem message={state.message} />
      <Field label="Code" name="code" inputMode="numeric" autoComplete="one-time-code" maxLength={8} error={state.errors?.code} />
      <SubmitButton>Confirm email</SubmitButton>
    </form>
  );
}

export function ResendForm() {
  const [state, action, pending] = useActionState(resendConfirmation, {});
  return (
    <form action={action} className={styles.fine}>
      No email? Check your spam folder, or{" "}
      <button className={styles.link} disabled={pending}>
        send it again
      </button>
      . <span role="status">{state.done ?? state.message}</span>
    </form>
  );
}

export function ForgotForm() {
  const [state, action] = useActionState(sendPasswordReset, {});
  return (
    <form action={action} className={styles.form} noValidate>
      <Problem message={state.message} />
      {state.done && (
        <p className={styles.note} role="status">
          {state.done}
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
      <SubmitButton>{state.done ? "Send it again" : "Send reset link"}</SubmitButton>
    </form>
  );
}

export function NewPasswordForm() {
  const [state, action] = useActionState(saveNewPassword, {});
  return (
    <form action={action} className={styles.form} noValidate>
      <Problem message={state.message} />
      <Field
        label="New password"
        name="password"
        type="password"
        autoComplete="new-password"
        hint={PASSWORD_HINT}
        error={state.errors?.password}
      />
      <SubmitButton>Save new password</SubmitButton>
    </form>
  );
}

export function RoleForm({ fullName }: { fullName: string }) {
  const [state, action] = useActionState(chooseRole, { values: { full_name: fullName } });
  const [role, setRole] = useState<"student" | "employer">("student");
  return (
    <form action={action} className={styles.form} noValidate>
      <Problem message={state.message} />
      <input type="hidden" name="role" value={role} />
      <div className={styles.choices} role="group" aria-label="Who the account is for">
        {(["student", "employer"] as const).map((id) => (
          <button key={id} type="button" className={styles.choice} aria-pressed={role === id} onClick={() => setRole(id)}>
            {id === "student" ? "Student" : "Employer"}
          </button>
        ))}
      </div>
      <Field
        label="Your name"
        name="full_name"
        autoComplete="name"
        maxLength={120}
        defaultValue={state.values?.full_name}
        error={state.errors?.full_name}
      />
      <SubmitButton>Continue</SubmitButton>
    </form>
  );
}
