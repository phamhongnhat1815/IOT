export const escapeHtml = (v) => String(v ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
export function normalizeApiUrl(value, pageOrigin = '') {
  let url;
  try { url = new URL(value.trim()); } catch { throw new Error('Nhập địa chỉ API hợp lệ, ví dụ http://127.0.0.1:8000.'); }
  const host = url.hostname;
  const local = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(host) || /^10\.\d+\.\d+\.\d+$/.test(host) || /^192\.168\.\d+\.\d+$/.test(host) || /^172\.(1[6-9]|2\d|3[01])\.\d+\.\d+$/.test(host);
  if (url.username || url.password || url.search || url.hash || !['','/'].includes(url.pathname)) throw new Error('Địa chỉ API chỉ gồm giao thức, máy chủ và cổng.');
  if (url.protocol !== 'https:' && !(url.protocol === 'http:' && (local || url.origin === pageOrigin))) throw new Error('Dùng HTTPS hoặc địa chỉ mạng nội bộ khi thử trên cùng mạng.');
  if (pageOrigin.startsWith('https:') && url.protocol === 'http:') throw new Error('Web HTTPS cần API HTTPS. Với API trên Mac, mở web tại http://127.0.0.1:8000/web/ để dùng cùng máy chủ.');
  return url.origin;
}
export const devicePath = id => `/devices/${encodeURIComponent(id)}`;
export async function request(config, path, {method='GET', body, signal} = {}) {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) controller.abort();
  signal?.addEventListener('abort', abort, {once:true});
  const timeout = setTimeout(abort, 15000);
  try {
    const response = await fetch(`${config.origin}/v1${path}`, {method, signal:controller.signal, cache:'no-store', credentials:'omit', headers:{Authorization:`Bearer ${config.token}`,'Content-Type':'application/json'}, ...(body===undefined?{}:{body:JSON.stringify(body)})});
    const data = await response.json().catch(()=>null);
    if (!response.ok) {const e = new Error(typeof data?.detail === 'string'?data.detail:`Không hoàn tất yêu cầu (${response.status}).`); e.status=response.status; throw e;}
    return data;
  } catch (error) {
    if (error.name==='AbortError') throw new Error(signal?.aborted?'Yêu cầu đã hủy.':'API chưa phản hồi trong 15 giây. Kiểm tra kết nối và máy chủ.');
    if (error instanceof TypeError) throw new Error('Chưa kết nối được API. Kiểm tra địa chỉ, mạng và quyền CORS nếu dùng web trên máy chủ khác.');
    throw error;
  } finally {clearTimeout(timeout); signal?.removeEventListener('abort',abort);}
}
export function stepBars(history) {
  const values = Array.from({length:7},(_,i) => Number.isFinite(history?.[i]) && history[i]>=0?history[i]:null);
  const maximum = Math.max(1,...values.map(n=>n??0));
  return values.map(value=>({value,height:value===null?0:value/maximum*112}));
}
export function metricWarning(measurement, key, limits) {
  const value=measurement?.[key], rule=limits?.[key];
  return Number.isFinite(value) && rule?.enabled && (key!=='object_temp'||measurement.temperature_stable) && (value<rule.low||value>rule.high);
}
