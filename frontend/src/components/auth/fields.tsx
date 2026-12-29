"use client";

import { useId, useState } from "react";
import { useFormStatus } from "react-dom";
import styles from "./auth.module.css";

type FieldProps = {
  label: string;
  name: string;
  error?: string;
  hint?: React.ReactNode;
  aside?: React.ReactNode;
} & Pick<React.ComponentProps<"input">, "type" | "defaultValue" | "autoComplete" | "inputMode" | "maxLength">;

export function Field({ label, name, error, hint, aside, type = "text", ...input }: FieldProps) {
  const id = useId();
  const [shown, setShown] = useState(false);
  const isPassword = type === "password";
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ") || undefined;

  return (
    <div className={styles.field}>
      <div className={styles.fieldTop}>
        <label htmlFor={id}>{label}</label>
        {aside}
      </div>
      <div className={styles.inputBox}>
        <input
          {...input}
          id={id}
          name={name}
          type={isPassword && shown ? "text" : type}
          className={styles.input}
          aria-invalid={Boolean(error)}
          aria-describedby={describedBy}
          spellCheck={false}
        />
        {isPassword && (
          <button
            type="button"
            className={styles.show}
            aria-label={shown ? "Hide password" : "Show password"}
            onClick={() => setShown(!shown)}
          >
            {shown ? "Hide" : "Show"}
          </button>
        )}
      </div>
      {hint && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
      {error && (
        <span id={`${id}-error`} className={styles.error} role="alert">
          {error}
        </span>
      )}
    </div>
  );
}

export function SubmitButton({ children, busy = "One moment" }: { children: React.ReactNode; busy?: string }) {
  const { pending } = useFormStatus();
  return (
    <button type="submit" className={`${styles.button} ${styles.primary}`} disabled={pending}>
      {pending ? busy : children}
    </button>
  );
}

export const PASSWORD_HINT = "At least 12 characters. A short sentence is easy to remember.";
