import type { Overview, Profile, Schedule, Session } from './types';

export const demoProfile: Profile = { id: 'demo-caregiver', name: 'Người theo dõi', devices: ['DEMO-01'], push_enabled: false };
export function makeDemo(): { overview: Overview; schedules: Schedule[]; sessions: Session[] } {
  const now = new Date();
  const measured = new Date(now.getTime() - 12 * 60000).toISOString();
  return {
    overview: {
      device_id: 'DEMO-01', device_status: 'unknown', collector_heartbeat: null,
      latest: { session_id: 'demo-session-01', received_at: measured, complete: true, samples: 1500, expected: 1500, bpm: 76, spo2: 97.2, object_temp: 34.1, temperature_stable: true, reasons: [], calibration_status: 'unvalidated' },
      alerts: [],
      notifications: [{id: 'demo-notice', device_id: 'DEMO-01', kind: 'measurement_due', message: 'Đã đến giờ đo buổi sáng. Hãy dành ít phút để kiểm tra các chỉ số của bạn.', created_at: measured, read: false, mqtt_status: 'not_required'}],
      steps: {status: 'demo', total: 3240, updated_at: now.toISOString(), history: [1800, 2600, 2100, 3900, 2800, 4100, 3240]},
      limits: {bpm: {enabled: true, low: 60, high: 100}, spo2: {enabled: true, low: 95, high: 100}, object_temp: {enabled: false, low: 30, high: 40}},
    },
    schedules: [{id: 'demo-schedule', device_id: 'DEMO-01', hour: '08:00', weekdays: [0,1,2,3,4,5,6], grace_minutes: 30, enabled: true}],
    sessions: [{session_id: 'demo-session-01', received_at: measured, packets: 30}],
  };
}
