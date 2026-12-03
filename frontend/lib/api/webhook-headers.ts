/**
 * The gateway and the e-mail provider reach Django through the `/api` proxy, and each proves who it is with its own
 * headers. Only these routes forward a header of the caller, and only the ones listed: everything else stays here.
 */
const WEBHOOK_HEADERS = new Map<string, readonly string[]>([
  ["webhooks/asaas", ["asaas-access-token"]],
  ["webhooks/resend", ["svix-id", "svix-timestamp", "svix-signature"]],
]);

/** The `[name, value]` pairs to copy from the incoming request when calling Django's `route` (without slashes around). */
export function webhookHeaders(route: string, incoming: Headers): [string, string][] {
  return (WEBHOOK_HEADERS.get(route) ?? []).flatMap((name): [string, string][] => {
    const value = incoming.get(name);
    return value === null ? [] : [[name, value]];
  });
}
