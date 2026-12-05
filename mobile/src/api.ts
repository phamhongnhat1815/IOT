import type { Settings } from './types';

export function normalizeUrl(value: string): string {
  let u: URL;
  try { u = new URL(value.trim()); } catch { throw new Error('Nhập địa chỉ API, ví dụ http://192.168.1.10:8000'); }
  const h = u.hostname;
  const local = h === 'localhost' || h === '127.0.0.1' || h === '10.0.2.2' || /^10\.\d+\.\d+\.\d+$/.test(h) || /^192\.168\.\d+\.\d+$/.test(h) || /^172\.(1[6-9]|2\d|3[01])\.\d+\.\d+$/.test(h);
  if (u.username || u.password || u.search || u.hash || (u.pathname !== '/' && u.pathname !== '')) throw new Error('Địa chỉ API chỉ gồm giao thức, máy chủ và cổng.');
  if (u.protocol !== 'https:' && !(u.protocol === 'http:' && local)) throw new Error('Dùng HTTPS, hoặc HTTP với IP mạng nội bộ để thử tại chỗ.');
  return u.origin;
}

export async function request<T>(settings: Settings, path: string, method = 'GET', body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(`${normalizeUrl(settings.url)}/v1${path}`, {
      method, signal: controller.signal,
      headers: { Authorization: `Bearer ${settings.key}`, 'Content-Type': 'application/json' },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
    const value = await response.json().catch(() => null);
    if (!response.ok) throw new Error(typeof value?.detail === 'string' ? value.detail : `Yêu cầu không thành công (${response.status}).`);
    return value as T;
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') throw new Error('API không phản hồi trong 15 giây. Kiểm tra mạng và địa chỉ máy chủ.');
    if (error instanceof TypeError) throw new Error('Không kết nối được API. Kiểm tra Wi-Fi, địa chỉ IP và máy chủ đang chạy.');
    throw error;
  } finally { clearTimeout(timeout); }
}

export function devicePath(device: string) { return `/devices/${encodeURIComponent(device)}`; }
