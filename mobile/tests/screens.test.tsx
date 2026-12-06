import React from 'react';
import { afterEach, beforeEach, expect, jest, test } from '@jest/globals';
import { Alert, Text } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Provider } from '../src/state';
import Tabs from '../src/app/(tabs)/_layout';
import Home from '../src/app/(tabs)/index';
import Alerts from '../src/app/(tabs)/alerts';
import Health from '../src/app/(tabs)/health';
import Schedules from '../src/app/(tabs)/schedules';
import Settings from '../src/app/(tabs)/settings';
import { Disclosure, Measurements } from '../src/ui';
import { makeDemo } from '../src/demo';
import * as SecureStore from 'expo-secure-store';
import type { CareAlert } from '../src/types';

const account={id:'caregiver-test',name:'Người theo dõi',devices:['DEMO-01'],push_enabled:false};
const connection={mode:'live',url:'http://192.168.1.10:8000',key:'a'.repeat(40),device:'DEMO-01',goal:6000};
let data=makeDemo();

const wrapper=({children}:{children:React.ReactNode})=><Provider>{children}</Provider>;
const tabRoot=()=> <SafeAreaProvider initialMetrics={{frame:{x:0,y:0,width:390,height:844},insets:{top:0,bottom:0,left:0,right:0}}}><Provider><Tabs/></Provider></SafeAreaProvider>;

test('Optional details expand and collapse with an accessible state',async()=>{
  await render(<Disclosure title="Thông tin thêm" summary="Tóm tắt"><Text>Chi tiết thử</Text></Disclosure>);
  expect(screen.queryByText('Chi tiết thử')).toBeNull();
  expect(screen.getByRole('button',{name:'Thông tin thêm'}).props.accessibilityState.expanded).toBe(false);
  await fireEvent.press(screen.getByRole('button',{name:'Thông tin thêm'}));
  expect(screen.getByRole('button',{name:'Thông tin thêm'}).props.accessibilityState.expanded).toBe(true);
  expect(screen.getByText('Chi tiết thử')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button',{name:'Thông tin thêm'}));
  expect(screen.getByRole('button',{name:'Thông tin thêm'}).props.accessibilityState.expanded).toBe(false);
  expect(screen.queryByText('Chi tiết thử')).toBeNull();
});

test('Health switches between session and activity without losing the selected measurement',async()=>{
  await render(<Health/>,{wrapper});
  expect(await screen.findByText('76')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button',{name:'Chọn phiên đo'}));
  await fireEvent.press(screen.getByRole('button',{name:'Xem'}));
  await waitFor(()=>expect(screen.getByText('Đang xem')).toBeTruthy());
  await fireEvent.press(screen.getByRole('button',{name:'Chi tiết phiên đo'}));
  expect(screen.getByText('Đã nhận đủ phiên')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button',{name:'Vận động'}));
  expect(screen.getByText('Số bước trong 7 ngày gần nhất')).toBeTruthy();
  expect(screen.queryByText('76')).toBeNull();
  await fireEvent.press(screen.getByRole('button',{name:'Phiên đo'}));
  expect(screen.getByText('76')).toBeTruthy();
});

test('Missing measurements keep their reason and never display a numeric result or a threshold warning',async()=>{
  const data=makeDemo().overview;
  await render(<Measurements value={{...data.latest!,bpm:null,spo2:null,reasons:['Tín hiệu IR chưa đủ chất lượng.']}} limits={data.limits}/>);
  expect(screen.getAllByText(/Chưa có kết quả/)).toHaveLength(2);
  expect(screen.getAllByText(/Tín hiệu IR chưa đủ chất lượng/).length).toBeGreaterThan(0);
  expect(screen.queryByText('76')).toBeNull();
  expect(screen.queryByText('97.2')).toBeNull();
  expect(screen.getByText('34.1')).toBeTruthy();
  expect(screen.queryByText(/Ngoài ngưỡng/)).toBeNull();
});

beforeEach(()=>{
  data=makeDemo();
  jest.mocked(SecureStore.getItemAsync).mockImplementation(async key=>key==='signal-lab-settings'?JSON.stringify(connection):null);
  jest.spyOn(globalThis,'fetch').mockImplementation(async(input,options)=>{
    const path=new URL(String(input)).pathname;
    const method=options?.method||'GET';
    const body=options?.body?JSON.parse(String(options.body)):{};
    let result:unknown={};
    if(path.endsWith('/profile')) result=account;
    else if(path.endsWith('/overview')) result=data.overview;
    else if(path.includes('/alerts/')) {
      const row=data.overview.alerts[0];
      if(path.endsWith('/accept')) Object.assign(row,{care_status:'accepted',accepted_by:account.id,accepted_name:account.name,accepted_at:new Date().toISOString()});
      else if(path.endsWith('/silence')) Object.assign(row,{silence_status:'queued'});
      else Object.assign(row,{care_status:'closed',outcome:body.outcome,closed_at:new Date().toISOString()});
    }
    else if(path.includes('/schedules')) {
      if(method==='POST') data.schedules.push({...body,id:'new-schedule',device_id:'DEMO-01'});
      if(method==='PUT') data.schedules=data.schedules.map(row=>path.endsWith('/'+row.id)?{...row,...body}:row);
      if(method==='DELETE') data.schedules=data.schedules.filter(row=>!path.endsWith('/'+row.id));
      result=data.schedules;
    }
    else if(path.endsWith('/sessions')) result=data.sessions;
    else if(path.includes('/sessions/')) result=data.overview.latest;
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(result))} as Response;
  });
  jest.spyOn(Alert,'alert').mockImplementation((_title,_message,buttons)=>{
    buttons?.find(b=>b.text==='Xác nhận')?.onPress?.();
  });
});
afterEach(async()=>{await cleanup();jest.restoreAllMocks();});

test('All five menu items keep their existing routes',async()=>{
  const app=await renderRouter({_layout:tabRoot,index:Home,alerts:Alerts,health:Health,schedules:Schedules,settings:Settings},{initialUrl:'/'});
  for(const [label,path] of [['Cảnh báo','/alerts'],['Sức khỏe','/health'],['Lịch đo','/schedules'],['Cài đặt','/settings'],['Tổng quan','/']]){
    const labels=screen.getAllByText(label);
    await fireEvent.press(labels[labels.length-1]);
    await waitFor(()=>expect(app.getPathname()).toBe(path));
  }
});

test('Schedule form rejects invalid values, saves, edits and toggles the same schedule',async()=>{
  await render(<Schedules/>,{wrapper});
  await screen.findByText('08:00');
  await fireEvent.press(screen.getByRole('button',{name:'Thêm lịch đo'}));
  const hour=screen.getByLabelText('Giờ đo (HH:mm · UTC+7)');
  const grace=screen.getByLabelText('Khoảng chờ trước khi tính bỏ lịch (phút)');
  await fireEvent.changeText(hour,'25:00');
  await fireEvent.changeText(grace,'0');
  await fireEvent.press(screen.getByRole('button',{name:'Lưu lịch đo'}));
  expect(screen.getByText(/Giờ đo phải theo định dạng/)).toBeTruthy();
  expect(screen.getByText('Khoảng chờ phải từ 1 đến 1440 phút.')).toBeTruthy();
  await fireEvent.changeText(hour,'09:15');
  await fireEvent.changeText(grace,'20');
  await fireEvent.press(screen.getByRole('checkbox',{name:'CN'}));
  await fireEvent.press(screen.getByRole('button',{name:'Lưu lịch đo'}));
  await waitFor(()=>expect(screen.queryByText('Lịch đo mới')).toBeNull());
  expect(screen.getByText('09:15')).toBeTruthy();
  const editButtons=screen.getAllByRole('button',{name:'Sửa'});
  await fireEvent.press(editButtons[editButtons.length-1]);
  await fireEvent.changeText(screen.getByLabelText('Giờ đo (HH:mm · UTC+7)'),'10:30');
  await fireEvent.press(screen.getByRole('button',{name:'Lưu lịch đo'}));
  await waitFor(()=>expect(screen.getByText('10:30')).toBeTruthy());
  await fireEvent(screen.getByLabelText('Bật lịch 10:30'),'valueChange',false);
  await waitFor(()=>expect(screen.getByLabelText('Bật lịch 10:30').props.value).toBe(false));
  const deleteButtons=screen.getAllByRole('button',{name:'Xóa'});
  await fireEvent.press(deleteButtons[deleteButtons.length-1]);
  await waitFor(()=>expect(screen.queryByText('10:30')).toBeNull());
});

test('Schedule form prevents an empty repeat-day selection and cancel preserves the old list',async()=>{
  await render(<Schedules/>,{wrapper});
  await screen.findByText('08:00');
  await fireEvent.press(screen.getByRole('button',{name:'Thêm lịch đo'}));
  for(const d of ['T2','T3','T4','T5','T6','T7','CN']) await fireEvent.press(screen.getByRole('checkbox',{name:d}));
  await fireEvent.press(screen.getByRole('button',{name:'Lưu lịch đo'}));
  expect(screen.getByText('Chọn ít nhất một ngày lặp lại.')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button',{name:'Hủy chỉnh sửa'}));
  expect(screen.getByText('08:00')).toBeTruthy();
  expect(screen.getAllByRole('button',{name:'Sửa'})).toHaveLength(1);
});

test('Settings validates fields inline and preserves the connected account after invalid input',async()=>{
  await render(<Settings/>,{wrapper});
  await screen.findByText('Thiết bị được cấp quyền: DEMO-01');
  await fireEvent.changeText(screen.getByLabelText('Mục tiêu bước mỗi ngày'),'0');
  await fireEvent.press(screen.getByRole('button',{name:'Lưu và kiểm tra kết nối'}));
  expect(screen.getByText('Mục tiêu bước phải từ 100 đến 100.000.')).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Địa chỉ API'),'not-an-address');
  await fireEvent.press(screen.getByRole('button',{name:'Lưu và kiểm tra kết nối'}));
  expect(screen.getByDisplayValue('not-an-address')).toBeTruthy();
  expect(screen.getByText(/Nhập địa chỉ API/)).toBeTruthy();
  expect(screen.getByText('Thiết bị được cấp quyền: DEMO-01')).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Địa chỉ API'),connection.url);
  await fireEvent.changeText(screen.getByLabelText('Mục tiêu bước mỗi ngày'),'7000');
  await fireEvent.press(screen.getByRole('button',{name:'Lưu và kiểm tra kết nối'}));
  await waitFor(()=>expect(screen.getByDisplayValue('7000')).toBeTruthy());
});

test('Support closure never claims to clear the device alarm',async()=>{
  data.overview.alerts=[{id:'alert-test',event_id:'event-test',device_id:'DEMO-01',kind:'sos',alarm_state:'active',care_status:'open',received_at:new Date().toISOString()} satisfies CareAlert];
  await render(<Alerts/>,{wrapper});
  expect(await screen.findByText('Yêu cầu SOS')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button',{name:'Tôi tiếp nhận hỗ trợ'}));
  await waitFor(()=>expect(screen.getByRole('button',{name:'Đã hỗ trợ'})).toBeTruthy());
  await fireEvent.press(screen.getByRole('button',{name:'Đã hỗ trợ'}));
  await waitFor(()=>expect(screen.getByText('Đã kết thúc')).toBeTruthy());
  await fireEvent.press(screen.getByRole('button',{name:'Tất cả sự cố'}));
  expect(screen.getByText('Đã kết thúc')).toBeTruthy();
  expect(screen.getByText('Chưa nhận xác nhận tắt báo động từ ESP32.')).toBeTruthy();
  expect(screen.getByRole('button',{name:'Tắt còi'})).toBeTruthy();
  expect(jest.mocked(globalThis.fetch).mock.calls.some(([url])=>String(url).endsWith('/silence'))).toBe(false);
});

test('The caregiver can request silence without waiting or completing support',async()=>{
  data.overview.alerts=[{id:'alert-test',event_id:'event-test',device_id:'DEMO-01',kind:'fall',alarm_state:'active',care_status:'open',received_at:new Date().toISOString()}];
  await render(<Alerts/>,{wrapper});
  await screen.findByText('Phát hiện nghi ngã');
  await fireEvent.press(screen.getByRole('button',{name:'Tắt còi'}));
  await waitFor(()=>expect(screen.getByText('Đã gửi yêu cầu tắt còi. Bạn có thể tiếp tục thao tác.')).toBeTruthy());
  expect(screen.getByRole('button',{name:'Tôi tiếp nhận hỗ trợ'})).toBeTruthy();
  expect(screen.getByRole('button',{name:'Đã gửi yêu cầu tắt còi'}).props.accessibilityState.disabled).toBe(true);
  expect(screen.queryByText('ESP32 đã xác nhận tắt báo động.')).toBeNull();
  expect(data.overview.alerts[0].alarm_state).toBe('active');
});

test('Cancelling the silence confirmation leaves the alarm and support unchanged',async()=>{
  data.overview.alerts=[{id:'alert-test',event_id:'event-test',device_id:'DEMO-01',kind:'sos',alarm_state:'active',care_status:'open',received_at:new Date().toISOString()}];
  jest.mocked(Alert.alert).mockImplementation(()=>{});
  await render(<Alerts/>,{wrapper});
  await screen.findByText('Yêu cầu SOS');
  await fireEvent.press(screen.getByRole('button',{name:'Tắt còi'}));
  expect(jest.mocked(globalThis.fetch).mock.calls.some(([url])=>String(url).endsWith('/silence'))).toBe(false);
  expect(data.overview.alerts[0].alarm_state).toBe('active');
  expect(screen.getByRole('button',{name:'Tôi tiếp nhận hỗ trợ'})).toBeTruthy();
});

test('An unlinked app shows a connection action without sample results or sample labels',async()=>{
  jest.mocked(SecureStore.getItemAsync).mockResolvedValue(null);
  await render(<Home/>,{wrapper});
  expect(await screen.findByRole('button',{name:'Kết nối thiết bị'})).toBeTruthy();
  expect(screen.queryByText('76')).toBeNull();
  expect(screen.queryByText(/minh họa|dữ liệu mẫu/i)).toBeNull();
  expect(globalThis.fetch).not.toHaveBeenCalled();
});

test('Disconnect clears measurements and returns to the connection screen',async()=>{
  const app=await renderRouter({_layout:tabRoot,index:Home,alerts:Alerts,health:Health,schedules:Schedules,settings:Settings},{initialUrl:'/settings'});
  await screen.findByText('Thiết bị được cấp quyền: DEMO-01');
  await fireEvent.press(screen.getByRole('button',{name:'Ngắt kết nối và xóa mã trên máy'}));
  await screen.findByText('Chưa kết nối');
  const labels=screen.getAllByText('Tổng quan');
  await fireEvent.press(labels[labels.length-1]);
  await waitFor(()=>expect(app.getPathname()).toBe('/'));
  expect(screen.getByRole('button',{name:'Kết nối thiết bị'})).toBeTruthy();
  expect(screen.queryByText('76')).toBeNull();
});


test('Real step history preserves missing days and shows stale data and estimated distance',async()=>{
  data.overview.steps={status:'ready',total:120,updated_at:new Date().toISOString(),history:[null,null,null,null,null,50,120],stale:true,sensor_ok:true,unassigned:2,distance_m:78,step_length_m:0.65};
  await render(<Health/>,{wrapper});
  await screen.findByText('76');
  await fireEvent.press(screen.getByRole('button',{name:'Vận động'}));
  expect(screen.getByText('120 bước hôm nay')).toBeTruthy();
  expect(screen.getByText('Dữ liệu chưa được cập nhật gần đây.')).toBeTruthy();
  expect(screen.getAllByText('—')).toHaveLength(5);
  expect(screen.getByText(/Quãng đường ước tính: 78 m/)).toBeTruthy();
  expect(screen.getByText(/2 bước chưa xác định ngày/)).toBeTruthy();
});
