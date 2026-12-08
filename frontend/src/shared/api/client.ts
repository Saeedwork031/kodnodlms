let csrf = '';
const controllers = new Set<AbortController>();
export function setCsrf(value: string) {
  csrf = value;
}
export function clearRequests() {
  for (const c of controllers) c.abort();
  controllers.clear();
  csrf = '';
}

export class ApiError extends Error {
  constructor(message: string, public code: string, public fields: Record<string, string> = {}) {
    super(message);
  }
}

export async function rpc<T>(
  method: string,
  params: Record<string, unknown> = {},
  options: { post?: boolean; signal?: AbortSignal } = {},
): Promise<T> {
  const controller = new AbortController();
  controllers.add(controller);
  const abort = () => controller.abort();
  options.signal?.addEventListener('abort', abort, { once: true });
  if (options.signal?.aborted) controller.abort();
  const query = new URLSearchParams();
  if (!options.post)
    for (const [k, v] of Object.entries(params))
      if (v !== undefined && v !== null) query.set(k, String(v));
  try {
    const response = await fetch(`/api/method/${method}${query.size ? `?${query}` : ''}`, {
      method: options.post ? 'POST' : 'GET',
      credentials: 'same-origin',
      signal: controller.signal,
      headers: {
        Accept: 'application/json',
        ...(options.post
          ? { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': csrf }
          : {}),
      },
      body: options.post ? JSON.stringify(params) : undefined,
    });
    const json = await response.json().catch(() => null);
    const message = json?.message;
    if (!response.ok || message?.ok === false) {
      const error = message?.error;
      const fallback =
        response.status === 401
          ? 'Please sign in again.'
          : response.status === 403
          ? 'You do not have permission for this action.'
          : response.status === 429
          ? 'Too many requests. Please wait and try again.'
          : 'This request could not be completed. Please try again.';
      throw new ApiError(
        error?.message || fallback,
        error?.code ||
          (response.status === 401
            ? 'UNAUTHENTICATED'
            : response.status === 403
            ? 'FORBIDDEN'
            : response.status === 404
            ? 'NOT_FOUND'
            : 'REQUEST_FAILED'),
        error?.fields,
      );
    }
    return (message?.ok === true ? message.data : message) as T;
  } catch (error) {
    if (error instanceof ApiError || (error instanceof DOMException && error.name === 'AbortError'))
      throw error;
    throw new ApiError(
      'Connection lost. Your changes have not been confirmed. Please retry.',
      'NETWORK',
    );
  } finally {
    controllers.delete(controller);
    options.signal?.removeEventListener('abort', abort);
  }
}

export function command<T>(method: string, payload: Record<string, unknown>) {
  return rpc<T>(`daymark.api.v1.${method}`, { payload }, { post: true });
}
export const newKey = () => crypto.randomUUID();

export async function downloadFile(
  method: string,
  params: Record<string, unknown>,
  filename: string,
) {
  const controller = new AbortController();
  controllers.add(controller);
  try {
    const response = await fetch(`/api/method/daymark.api.v1.${method}`, {
      method: 'POST',
      credentials: 'same-origin',
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': csrf },
      body: JSON.stringify(params),
    });
    if (!response.ok || response.headers.get('content-type')?.includes('application/json')) {
      const result = await response.json().catch(() => null);
      throw new ApiError(
        result?.message?.error?.message || 'This file is unavailable. Refresh and try again.',
        result?.message?.error?.code || 'DOWNLOAD_FAILED',
      );
    }
    const file = await response.blob();
    const url = URL.createObjectURL(file),
      anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } finally {
    controllers.delete(controller);
  }
}
