import React from 'react';
import { Text, View } from 'react-native';
import { router } from 'expo-router';
import { useLab } from '../../state';
import { Body, Button, C, Card, Disclosure, Empty, F, Heading, Icon, IconTile, Measurements, Page, Small, Tag, formatTime, s } from '../../ui';

export default function Home() {
  const {overview:o,settings,profile}=useLab();
  const open=o?.alerts.filter(a=>a.care_status!=='closed')||[];
  return <Page title="Sức khỏe mỗi ngày" subtitle="Theo dõi chỉ số và chăm sóc người thân.">
    {open.length>0&&<Card style={{backgroundColor:C.redBg,borderColor:'#e5c2bc'}}><View style={s.row}><Icon name="alert-circle-outline" color={C.red}/><Tag tone="red">{open.length} sự cố đang mở</Tag></View><Heading>Người thân cần được hỗ trợ</Heading><Body>Kiểm tra sự cố và xác nhận khi bạn có thể tiếp nhận.</Body><Button title="Xem cảnh báo" danger onPress={()=>router.push('/alerts')}/></Card>}
    <View style={{gap:16}}><View style={s.row}><View style={{gap:3,flex:1}}><Heading>Phiên đo gần nhất</Heading><Small>{formatTime(o?.latest?.received_at)}</Small></View><Button secondary title="Lịch sử" onPress={()=>router.push('/health')}/></View><Measurements value={o?.latest||null} limits={o?.limits}/></View>
    <View style={{gap:14}}><Heading>Vận động hôm nay</Heading>
      {o?.steps.total!==null&&o?.steps.total!==undefined?<Card style={{backgroundColor:C.mint,borderColor:'#cee6e3'}}><View style={s.row}><View style={{gap:4,flex:1}}><Text style={{fontFamily:F.medium,fontSize:36,lineHeight:46,letterSpacing:-1,color:C.ink}}>{o.steps.total.toLocaleString('vi-VN')}<Text style={{fontFamily:F.regular,fontSize:14,letterSpacing:0}}> bước</Text></Text><Small>Mục tiêu {settings.goal.toLocaleString('vi-VN')} bước</Small></View><IconTile name="footsteps" background={C.white} size={50}/></View>
        <View accessibilityRole="progressbar" accessibilityLabel="Tiến độ mục tiêu bước" accessibilityValue={{min:0,max:100,now:Math.min(100,Math.round(o.steps.total/settings.goal*100))}} style={{height:8,borderRadius:4,backgroundColor:'#cee0df',overflow:'hidden'}}><View style={{height:8,width:`${Math.min(100,o.steps.total/settings.goal*100)}%`,backgroundColor:C.teal,borderRadius:4}}/></View><View style={s.row}><Small>Tiến độ mục tiêu ngày</Small><Text style={{fontFamily:F.medium,fontSize:14,color:C.teal}}>{Math.min(100,Math.round(o.steps.total/settings.goal*100))}%</Text></View>{o.steps.status==='ready'&&<Small>{o.steps.stale?'Dữ liệu chưa được cập nhật gần đây.':o.steps.sensor_ok===false?'Cảm biến đang gián đoạn.':'Đếm từ thiết bị đeo · đang thử nghiệm.'} Cập nhật: {formatTime(o.steps.updated_at)}</Small>}</Card>
        :<Empty title="Chưa có dữ liệu bước chân" detail="Số bước sẽ xuất hiện khi thiết bị gửi dữ liệu vận động."/>}
    </View>
    {!open.length&&<View style={[s.row,{alignItems:'flex-start'}]}><IconTile name="notifications-outline" size={36} color={C.muted} background={C.line}/><View style={{flex:1,gap:5}}><Text style={s.emptyTitle}>Không có cảnh báo đang chờ</Text><Small>Các yêu cầu hỗ trợ mới sẽ xuất hiện tại đây.</Small></View></View>}
    <Disclosure title="Thiết bị & người theo dõi" summary={settings.mode==='live'?settings.device:'Chưa kết nối thiết bị'}><View style={s.row}><Icon name="hardware-chip-outline"/><Body>{o?.device_id||settings.device||'Chưa liên kết'}</Body></View><Small>Người theo dõi: {profile.name}</Small><Small>Chưa xác minh trạng thái kết nối của thiết bị.</Small></Disclosure>
  </Page>;
}
