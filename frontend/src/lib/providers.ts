import "server-only";
import { env } from "./env";

export type Provider = "github" | "google";

/** Only offer the sign-in buttons that are switched on in Supabase. */
export async function enabledProviders(): Promise<Provider[]> {
  try {
    const response = await fetch(`${env.supabaseUrl}/auth/v1/settings`, {
      headers: { apikey: env.supabaseKey },
      next: { revalidate: 60 },
      signal: AbortSignal.timeout(5_000),
    });
    const { external } = (await response.json()) as { external: Partial<Record<Provider, boolean>> };
    return (["github", "google"] as const).filter((provider) => external[provider]);
  } catch {
    return [];
  }
}
