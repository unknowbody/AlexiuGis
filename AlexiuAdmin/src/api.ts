export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL || '';
  const response = await fetch(`${baseUrl}${path}`, {
    credentials: baseUrl ? 'include' : 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const text = await response.text();
  const data = text ? JSON.parse(text) : {};
  if (!response.ok) {
    throw new ApiError(data.error || data.message || '请求失败', response.status);
  }
  return data as T;
}

export function toJsonBody(value: unknown): RequestInit {
  return {
    body: JSON.stringify(value),
    method: 'POST',
  };
}
