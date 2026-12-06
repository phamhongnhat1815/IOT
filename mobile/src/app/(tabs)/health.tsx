import React, { useState } from 'react';
import { Text, View } from 'react-native';
import { useLab } from '../../state';
import type { Measurement } from '../../types';
import { Body, Button, C, Card, Choice, Disclosure, Empty, F, Heading, Measurements, Page, Small, Tag, formatTime, run, s } from '../../ui';

export default function Health() {
  const {overview:o,sessions,getMeasurement,settings} = useLab();
  const [selected,setSelected] = useState<Measurement|null>(null);
  const [loading,setLoading] = useState(false);
  const [source,setSource] = useState('');
  const [view,setView]=useState<'ppg'|'steps'>('ppg');
  const context = `${settings.mode}:${settings.device}`;
  const value = source===context && selected ? selected : o?.latest||null;
  async function choose(id:string) {setLoading(true);try{const r=await getMeasurement(id);setSelected(r);setSource(context);}finally{setLoading(false);}}
  return <Page title="Hồ sơ sức khỏe" subtitle="Xem lại kết quả đo và nhịp vận động của bạn.">
    <View style={{flexDirection:'row',gap:8}}>{(['ppg','steps'] as const).map(tab=><View key={tab} style={{flex:1}}><Choice label={tab==='ppg'?'Phiên đo':'Vận động'} selected={view===tab} onPress={()=>setView(tab)}/></View>)}</View>
    {view==='ppg'?<>
    <Disclosure title="Chọn phiên đo" summary={formatTime(value?.received_at)}>
      {!sessions.length&&<Small>Chưa nhận phiên đo để chọn.</Small>}
      {sessions.map(row=><View key={row.session_id} style={[s.row,{paddingVertical:8,borderTopWidth:1,borderTopColor:C.line}]}><View style={{flex:1,gap:4}}><Body>{formatTime(row.received_at)}</Body><Small>{row.packets} gói · {row.session_id}</Small>{row.session_id===value?.session_id&&<Tag>Đang xem</Tag>}</View><Button secondary title="Xem" disabled={loading} onPress={()=>run(()=>choose(row.session_id))}/></View>)}
    </Disclosure>
    <Measurements value={value} limits={o?.limits}/>
    {value&&<Disclosure title="Chi tiết phiên đo" summary={value.complete?'Đã nhận đủ dữ liệu':'Phiên đo chưa đầy đủ'}><Body>{value.complete?'Đã nhận đủ phiên':'Đang nhận hoặc thiếu dữ liệu'}</Body><Small>Mã phiên: {value.session_id}</Small><Small>{value.samples.toLocaleString('vi-VN')} / {value.expected.toLocaleString('vi-VN')} mẫu tín hiệu</Small><Small>Thời gian ghi nhận có thể khác thời gian đo nếu thiết bị gửi lại dữ liệu sau khi mất mạng.</Small></Disclosure>}
    </>:<>
    <Heading>Vận động trong tuần</Heading>
    {o?.steps.status==='ready'&&<Card><Heading>{o.steps.total===null?'Chưa có số bước hôm nay':`${o.steps.total.toLocaleString('vi-VN')} bước hôm nay`}</Heading><Small>Cập nhật máy chủ: {formatTime(o.steps.updated_at)}</Small>{o.steps.distance_m!=null&&<Small>Quãng đường ước tính: {Math.round(o.steps.distance_m).toLocaleString('vi-VN')} m · giả định {o.steps.step_length_m} m/bước.</Small>}<Small>{o.steps.stale?'Dữ liệu chưa được cập nhật gần đây.':o.steps.sensor_ok===false?'Cảm biến đang gián đoạn.':'Đếm từ cảm biến trên thiết bị đeo.'}</Small><Small>Thuật toán đang thử nghiệm; dấu — là ngày chưa có dữ liệu.</Small>{!!o.steps.unassigned&&<Small>{o.steps.unassigned.toLocaleString('vi-VN')} bước chưa xác định ngày do thiết bị chưa đồng bộ giờ.</Small>}</Card>}
    {o?.steps.history ? <Card><Small>Số bước trong 7 ngày gần nhất</Small><View style={{height:154,flexDirection:'row',gap:10,alignItems:'flex-end'}}>{o.steps.history.map((v,i)=><View key={i} style={{flex:1,gap:8,alignItems:'center'}}><Text style={{fontFamily:F.medium,fontSize:11,color:C.muted}}>{v===null?'—':v.toLocaleString('vi-VN')}</Text><View style={{height:(v??0)/Math.max(1,...o.steps.history!.map(n=>n??0))*95,width:'100%',maxWidth:36,borderTopLeftRadius:6,borderTopRightRadius:6,backgroundColor:i===6?C.teal:'#cbdde3'}}/><Text style={{fontFamily:F.regular,fontSize:13,color:C.muted}}>{i===6?'Nay':`-${6-i}`}</Text></View>)}</View></Card>
      : <Empty title="Chưa có lịch sử vận động" detail="Lịch sử sẽ được cập nhật khi có dữ liệu bước chân từ thiết bị."/>}
    </>}
  </Page>;
}
