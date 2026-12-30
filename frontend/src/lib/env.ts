import "server-only";

function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is missing. Add it to the .env file in the project root.`);
  return value.replace(/\/+$/, "");
}

export const env = {
  get supabaseUrl() {
    return required("SUPABASE_URL");
  },
  get supabaseKey() {
    return required("SUPABASE_PUBLISHABLE_KEY");
  },
  get siteUrl() {
    return required("SITE_URL");
  },
  get apiUrl() {
    return required("API_URL");
  },
  /** Whether the page with Adzuna jobs is open. The API checks the same switch. */
  get adzunaLive() {
    return /^(1|on|true|yes)$/i.test(process.env.ADZUNA_LIVE ?? "");
  },
  /** "code" shows a box for the 6-digit code. "link" asks the person to open the email. */
  get emailMode() {
    return process.env.AUTH_EMAIL_MODE === "code" ? "code" : "link";
  },
};
