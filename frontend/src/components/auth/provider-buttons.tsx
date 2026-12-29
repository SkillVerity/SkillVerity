import { GitHubIcon, GoogleIcon } from "@/components/icons";
import { continueWith } from "@/lib/auth-actions";
import type { Provider } from "@/lib/providers";
import styles from "./auth.module.css";

const LABELS = { github: "GitHub", google: "Google" };

export function ProviderButtons({ providers, role }: { providers: Provider[]; role?: "student" | "employer" }) {
  if (!providers.length) return null;
  return (
    <>
      <div className={styles.providers}>
        {providers.map((provider) => (
          <form key={provider} action={continueWith}>
            <input type="hidden" name="provider" value={provider} />
            {role && <input type="hidden" name="role" value={role} />}
            <button className={`${styles.button} ${styles.secondary}`}>
              {provider === "github" ? <GitHubIcon /> : <GoogleIcon />}
              Continue with {LABELS[provider]}
            </button>
          </form>
        ))}
      </div>
      <p className={styles.fine}>Or use your email</p>
    </>
  );
}
