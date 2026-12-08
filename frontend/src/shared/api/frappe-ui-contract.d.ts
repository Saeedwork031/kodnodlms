// Narrow boundary for the pinned Frappe UI resource API. Application types stay strict;
// upstream ships uncompiled component sources which use a different compiler policy.
export function createResource(options: Record<string, unknown>): {
  data: unknown;
  loading: boolean;
  error: unknown;
  fetch(params?: unknown): Promise<unknown>;
  abort(): void;
  reset(): void;
};
