import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from 'react';
import { AppState, Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';
import { request, devicePath, normalizeUrl } from './api';
import { disablePush } from './notifications';
import type { Overview, Profile, Settings, Schedule, ScheduleBody, Session, Measurement } from './types';

const defaults: Settings = {mode: 'demo', url: '', key: '', device: '', goal: 6000};
const unlinkedProfile: Profile = {id:'',name:'Chưa liên kết',devices:[],push_enabled:false};
type ContextValue = {
  settings: Settings; profile: Profile; overview: Overview | null; schedules: Schedule[]; sessions: Session[];
  busy: boolean; error: string; updated: string | null; ready: boolean;
  connect: (settings: Settings) => Promise<void>; refresh: () => Promise<void>; logout: () => Promise<void>;
  accept: (id: string) => Promise<void>; close: (id: string, outcome: string) => Promise<void>;
  silence: (id: string) => Promise<void>;
  saveSchedule: (body: ScheduleBody, id?: string) => Promise<void>; deleteSchedule: (id: string) => Promise<void>;
  readNotice: (id: string) => Promise<void>;
  getMeasurement: (id: string) => Promise<Measurement>;
};
const Context = createContext<ContextValue | null>(null);

const fetchData = async (s: Settings) => Promise.all([
  request<Overview>(s, `${devicePath(s.device)}/overview`),
  request<Schedule[]>(s, `${devicePath(s.device)}/schedules`),
  request<Session[]>(s, `${devicePath(s.device)}/sessions`),
]);

export function Provider({ children }: {children: React.ReactNode}) {
  const [settings, setSettings] = useState(defaults);
  const current = useRef(settings);
  const [profile, setProfile] = useState(unlinkedProfile);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [updated, setUpdated] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const working = useRef(false);
  const generation = useRef(0);

  const install = useCallback((data: Awaited<ReturnType<typeof fetchData>>) => {
    setOverview(data[0]); setSchedules(data[1]); setSessions(data[2]); setUpdated(new Date().toISOString());
  }, []);
  const persist = async (s: Settings) => {
    // Native credentials are encrypted; browser preview never persists secrets.
    if (Platform.OS !== 'web') await SecureStore.setItemAsync('signal-lab-settings', JSON.stringify(s));
  };

  useEffect(() => {
    (async () => {
      try {
        const saved = Platform.OS !== 'web' ? await SecureStore.getItemAsync('signal-lab-settings') : null;
        if (saved) {
          const s = JSON.parse(saved) as Settings;
          if (!Number.isInteger(s.goal) || s.goal < 100 || s.goal > 100000) s.goal = defaults.goal;
          if (s.mode === 'live') {
            if (typeof s.key !== 'string' || s.key.length < 32 || typeof s.device !== 'string' || !/^[A-Za-z0-9_-]{1,31}$/.test(s.device)) throw new Error('Invalid saved settings');
            normalizeUrl(s.url);
            setOverview(null); setSchedules([]); setSessions([]);
            setSettings(s); current.current = s;
          } else {
            const restored = {...defaults, goal:s.goal};
            setSettings(restored); current.current = restored;
          }
        }
      } catch { setError('Không đọc được cấu hình đã lưu. Bạn có thể kết nối lại trong Cài đặt.'); }
      finally { setReady(true); }
    })();
  }, []);

  const refresh = useCallback(async () => {
    if (!ready || current.current.mode === 'demo' || working.current) return;
    working.current = true; setBusy(true);
    const g = generation.current; const s = current.current;
    try {
      const p = await request<Profile>(s, '/profile');
      if (!p.devices.includes(s.device)) throw new Error('Thiết bị không còn trong danh sách được liên kết.');
      const data = await fetchData(s);
      if (g === generation.current) { setProfile(p); install(data); setError(''); }
    } catch (e) { if (g === generation.current) setError((e as Error).message); }
    finally { working.current = false; setBusy(false); }
  }, [ready, install]);

  useEffect(() => {
    if (settings.mode !== 'live' || !ready) return;
    void refresh();
    const timer = setInterval(() => { if (AppState.currentState === 'active') void refresh(); }, 15000);
    const listener = AppState.addEventListener('change', state => { if (state === 'active') void refresh(); });
    return () => { clearInterval(timer); listener.remove(); };
  }, [settings, ready, refresh]);

  async function connect(candidate: Settings) {
    if (working.current) throw new Error('Đang xử lý yêu cầu trước, vui lòng thử lại.');
    working.current = true; setBusy(true);
    try {
      if (!Number.isInteger(candidate.goal) || candidate.goal < 100 || candidate.goal > 100000) throw new Error('Mục tiêu bước từ 100 đến 100.000.');
      let next = {...candidate};
      if (current.current.mode === 'live' && (next.mode !== 'live' || next.url !== current.current.url || next.key !== current.current.key || next.device !== current.current.device)) {
        await disablePush(current.current);
      }
      if (next.mode === 'demo') {
        next = {...next, url: '', key: '', device: ''};
        await persist(next);
        setOverview(null); setSchedules([]); setSessions([]); setUpdated(null); setProfile(unlinkedProfile);
      } else {
        next.url = normalizeUrl(next.url); next.key = next.key.trim();
        const p = await request<Profile>(next, '/profile');
        next.device = next.device || p.devices[0];
        if (!p.devices.includes(next.device)) throw new Error('Mã truy cập chưa được cấp quyền cho thiết bị này.');
        const data = await fetchData(next);
        await persist(next); setProfile(p); install(data);
      }
      generation.current++; current.current = next; setSettings(next); setError('');
    } finally { working.current = false; setBusy(false); }
  }

  async function mutate(path: string, method = 'POST', body?: unknown) {
    if (current.current.mode !== 'live') throw new Error('Kết nối thiết bị trong Cài đặt để thực hiện thao tác này.');
    if (working.current) throw new Error('Đang xử lý yêu cầu khác.');
    working.current = true; setBusy(true);
    try {
      const s = current.current;
      await request(s, `${devicePath(s.device)}${path}`, method, body);
      install(await fetchData(s)); setError('');
    } catch (e) { setError((e as Error).message); throw e; }
    finally { working.current = false; setBusy(false); }
  }

  async function accept(id: string) {
    const a = overview?.alerts.find(r => r.id === id); if (!a) return;
    return mutate(`/alerts/${encodeURIComponent(a.event_id)}/accept`);
  }
  async function close(id: string, outcome: string) {
    const a = overview?.alerts.find(r => r.id === id); if (!a) return;
    return mutate(`/alerts/${encodeURIComponent(a.event_id)}/close`, 'POST', {outcome});
  }
  async function silence(id: string) {
    const a = overview?.alerts.find(r => r.id === id); if (!a) return;
    return mutate(`/alerts/${encodeURIComponent(a.event_id)}/silence`);
  }
  async function saveSchedule(body: ScheduleBody, id?: string) {
    return mutate(`/schedules${id ? '/' + encodeURIComponent(id) : ''}`, id ? 'PUT' : 'POST', body);
  }
  async function deleteSchedule(id: string) {
    return mutate(`/schedules/${encodeURIComponent(id)}`, 'DELETE');
  }
  async function readNotice(id: string) {
    return mutate(`/notifications/${encodeURIComponent(id)}/read`);
  }
  async function getMeasurement(id: string) {
    return request<Measurement>(settings, `${devicePath(settings.device)}/sessions/${encodeURIComponent(id)}`);
  }
  async function logout() { await connect({...defaults, goal: settings.goal}); }

  return <Context.Provider value={{settings, profile, overview, schedules, sessions, busy, error, updated, ready, connect, refresh, logout, accept, close, silence, saveSchedule, deleteSchedule, readNotice, getMeasurement}}>{children}</Context.Provider>;
}
export function useLab() { const c = useContext(Context); if (!c) throw new Error('Missing Provider'); return c; }
