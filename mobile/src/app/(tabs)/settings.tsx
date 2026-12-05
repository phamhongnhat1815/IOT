import React, { useState } from 'react';
import { Alert, View } from 'react-native';
import { useLab } from '../../state';
import { enablePush, disablePush } from '../../notifications';
import { normalizeUrl } from '../../api';
import { Body, Button, C, Card, Disclosure, FormError, Heading, IconTile, Input, Page, Small, Tag, confirm, run, s } from '../../ui';

export default function Settings() {
  const {settings} = useLab();
  return <SettingsForm key={`${settings.mode}:${settings.url}:${settings.device}:${settings.goal}`}/>;
}

function SettingsForm() {
  const {settings,profile,busy,connect,logout} = useLab();
  const [url,setUrl] = useState(settings.url);
  const [key,setKey] = useState('');
  const [device,setDevice] = useState(settings.device);
  const [goal,setGoal] = useState(String(settings.goal));
  const [pushBusy,setPushBusy] = useState(false);
  const [message,setMessage] = useState('');
  const [errors,setErrors] = useState<Record<string,string>>({});
  async function save() {
    setMessage('');
    const next:Record<string,string>={};
    if(!Number.isInteger(Number(goal))||Number(goal)<100||Number(goal)>100000) next.goal='Mục tiêu bước phải từ 100 đến 100.000.';
    try{normalizeUrl(url);}catch(error){next.url=(error as Error).message;}
    setErrors(next);
    if(Object.keys(next).length) return;
    try {
      await connect({mode:'live',url,key:key || settings.key,device,goal:Number(goal)});
      setKey('');
      setMessage('Đã kết nối thiết bị.');
    } catch(error) {setErrors({submit:(error as Error).message});}
  }
  async function push(enabled: boolean) {
    setPushBusy(true);
    try {if(enabled)await enablePush(settings);else await disablePush(settings); Alert.alert('Thông báo',enabled?'Đã đăng ký nhận thông báo trên điện thoại này.':'Đã hủy đăng ký trên điện thoại này.');}
    finally {setPushBusy(false);}
  }
  return <Page title="Cài đặt" subtitle="Thiết bị, mục tiêu vận động và thông báo của bạn." requiresDevice={false}>
    <Card><View style={[s.row,{flexWrap:'wrap'}]}><View style={{flexDirection:'row',gap:10,alignItems:'center'}}><IconTile name="watch-outline"/><Heading>Kết nối thiết bị</Heading></View><Tag tone={settings.mode==='demo'?'amber':'neutral'}>{settings.mode==='demo'?'Chưa kết nối':settings.device}</Tag></View>
        <Input label="Địa chỉ API" error={errors.url} value={url} onChangeText={setUrl} placeholder="http://192.168.1.10:8000" autoCapitalize="none" autoCorrect={false} keyboardType="url"/>
        <Input label="Mã truy cập" value={key} onChangeText={setKey} placeholder={settings.key?'Đã lưu mã; để trống để giữ nguyên':'Nhập mã truy cập được cấp'} secureTextEntry autoCapitalize="none" autoCorrect={false}/>
        <Input label="Mã thiết bị" value={device} onChangeText={setDevice} placeholder="esp32-01 (để trống để chọn thiết bị đầu tiên)" autoCapitalize="none" autoCorrect={false}/>
        <Small>Sử dụng địa chỉ máy chủ và mã truy cập do người quản lý thiết bị cung cấp.</Small>
      <View style={{borderTopWidth:1,borderTopColor:C.line,paddingTop:16,gap:10}}><Heading>Mục tiêu vận động</Heading><Input label="Mục tiêu bước mỗi ngày" error={errors.goal} value={goal} onChangeText={setGoal} keyboardType="number-pad"/></View>
      <FormError message={errors.submit}/>
      <Button title={busy?'Đang kết nối…':'Lưu và kiểm tra kết nối'} onPress={()=>run(save)} disabled={busy||pushBusy}/>
      {!!message && <Small style={{color:C.teal}}>{message}</Small>}
    </Card>
    {settings.mode==='live' && <Card><Heading>Người theo dõi</Heading><Body>{profile.name}</Body><Small>Thiết bị được cấp quyền: {profile.devices.join(', ')}</Small>
      <Button secondary title="Ngắt kết nối và xóa mã trên máy" disabled={busy||pushBusy} onPress={()=>confirm('Ngắt kết nối','Hủy đăng ký thông báo và xóa mã truy cập lưu trên điện thoại?',logout)}/></Card>}
    <Card><View style={s.row}><IconTile name="notifications-outline" color={C.blue} background={C.blueBg}/><View style={{flex:1}}><Heading>Thông báo</Heading></View></View><Body>Nhận lời nhắc đo và cảnh báo khi người thân cần hỗ trợ.</Body>
      <Small>{settings.mode==='demo'?'Kết nối thiết bị để bật thông báo.':profile.push_enabled?'Cho phép thông báo để nhận cập nhật khi không mở ứng dụng.':'Dịch vụ thông báo chưa được bật. Liên hệ người quản lý thiết bị.'}</Small>
      <Button title="Cho phép và đăng ký thông báo" disabled={busy||pushBusy||settings.mode!=='live'||!profile.push_enabled} onPress={()=>run(()=>push(true))}/>
      {settings.mode==='live' && <Button secondary title="Hủy đăng ký điện thoại này" disabled={busy||pushBusy} onPress={()=>run(()=>push(false))}/>}
      <Small>Điện thoại cần có kết nối Internet và cho phép ứng dụng gửi thông báo.</Small>
    </Card>
    <Disclosure title="Về Signal Lab"><Body>Cùng bạn theo dõi sức khỏe và chăm sóc người thân mỗi ngày.</Body><Small>Kết quả mang tính tham khảo, không thay thế chẩn đoán y khoa.</Small><Small>Thời gian hiển thị theo giờ Việt Nam (UTC+7).</Small></Disclosure>
  </Page>;
}
