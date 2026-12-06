import React, { useState } from 'react';
import { View } from 'react-native';
import { useLab } from '../../state';
import { Body, Button, C, Card, Choice, Disclosure, Empty, Heading, Page, Small, Tag, careLabels, confirm, formatTime, mqttLabels, noticeLabels, run, s } from '../../ui';

export default function Alerts() {
  const {overview:o, profile, busy, accept, close, silence, readNotice} = useLab();
  const [filter,setFilter] = useState<'open'|'all'>('open');
  const rows = o?.alerts.filter(a=>filter==='all'||a.care_status!=='closed'||a.alarm_state==='active') || [];
  return <Page title="Cảnh báo" subtitle="Tiếp nhận sự cố và theo dõi quá trình hỗ trợ.">
    <View style={{flexDirection:'row',gap:8}}>{(['open','all'] as const).map(f=><Choice key={f} label={f==='open'?'Đang cần hỗ trợ':'Tất cả sự cố'} selected={filter===f} onPress={()=>setFilter(f)}/>)}</View>
    {!rows.length && <Empty title="Chưa có sự cố trong danh sách" detail="Sự cố SOS/nghi ngã đã nhận từ thiết bị sẽ xuất hiện tại đây."/>}
    {rows.map(a=><Card key={a.id} style={{borderColor:a.care_status==='open'?'#E7C4BD':C.line}}>
      <View style={[s.row,{flexWrap:'wrap'}]}><Heading>{a.kind==='sos'?'Yêu cầu SOS':'Phát hiện nghi ngã'}</Heading><Tag tone={a.care_status==='open'?'red':a.care_status==='accepted'?'amber':'neutral'}>{careLabels[a.care_status]}</Tag></View>
      <Small>{a.device_id} · Máy chủ nhận {formatTime(a.received_at)}</Small>
      <Body>{a.alarm_state==='cleared'?'ESP32 đã xác nhận tắt báo động.':a.silence_status==='queued'||a.silence_status==='sent'?'Đã gửi yêu cầu tắt còi. Bạn có thể tiếp tục thao tác.':a.silence_status==='unconfirmed'?'Yêu cầu tắt còi đã hết hạn, chưa xác nhận được từ thiết bị.':'Chưa nhận xác nhận tắt báo động từ ESP32.'}</Body>
      {a.alarm_state==='active'&&<View style={{gap:8}}><Small>Nếu bạn chưa ở cạnh người cần hỗ trợ, hãy giữ còi để thu hút sự chú ý. Tiếp nhận hỗ trợ không tự tắt còi.</Small><Button secondary title={a.silence_status==='queued'||a.silence_status==='sent'?'Đã gửi yêu cầu tắt còi':a.silence_status==='unconfirmed'?'Gửi lại yêu cầu tắt còi':'Tắt còi'} disabled={busy||a.silence_status==='queued'||a.silence_status==='sent'} onPress={()=>confirm('Tắt còi', 'Bạn đang ở cạnh và có thể hỗ trợ ngay? Gửi yêu cầu tắt còi cho sự cố này?',()=>silence(a.id))}/></View>}
      {a.accepted_name && <Small>{a.accepted_name} tiếp nhận lúc {formatTime(a.accepted_at)}</Small>}
      {a.care_status==='open' && <Button title="Tôi tiếp nhận hỗ trợ" disabled={busy} onPress={()=>confirm('Tiếp nhận sự cố','Xác nhận bạn sẽ liên hệ và hỗ trợ người đeo thiết bị?',()=>accept(a.id))}/>}
      {a.care_status==='accepted' && a.accepted_by===profile.id && <View style={{gap:8}}><Small>Kết quả hỗ trợ</Small>{[['contacted','Đã liên hệ'],['assisted','Đã hỗ trợ'],['false_alarm','Báo nhầm']].map(([key,label])=><Button key={key} secondary title={label} disabled={busy} onPress={()=>confirm('Kết thúc hỗ trợ',`Ghi nhận: ${label}. Thao tác này không tự tắt còi.`,()=>close(a.id,key))}/>)}</View>}
      {a.care_status==='closed' && <Small>Kết thúc {formatTime(a.closed_at)} · {({contacted:'Đã liên hệ',assisted:'Đã hỗ trợ',false_alarm:'Báo nhầm'} as Record<string,string>)[a.outcome||'']}</Small>}
      <Disclosure title="Thông tin sự cố"><Small>Mã sự cố: {a.event_id}</Small><Small>Ghi nhận hỗ trợ không tự tắt báo động trên thiết bị.</Small></Disclosure>
    </Card>)}
    <Heading>Nhắc đo & chỉ số</Heading>
    {!o?.notifications.length && <Small>Chưa có thông báo nhắc đo, bỏ lịch hoặc vượt ngưỡng.</Small>}
    {o?.notifications.map(n=><Card key={n.id} style={{borderLeftWidth:4,borderLeftColor:n.read?C.line:C.teal}}><View style={[s.row,{flexWrap:'wrap'}]}><Heading>{noticeLabels[n.kind]||n.kind}</Heading><Tag tone={n.read?'neutral':'amber'}>{n.read?'Đã đọc':'Chưa đọc'}</Tag></View><Body>{n.message}</Body><Small>{formatTime(n.created_at)}</Small><Small>{mqttLabels[n.mqtt_status]||n.mqtt_status}</Small>{!n.read && <Button secondary title="Đánh dấu đã đọc" disabled={busy} onPress={()=>run(()=>readNotice(n.id))}/>}</Card>)}
  </Page>;
}
