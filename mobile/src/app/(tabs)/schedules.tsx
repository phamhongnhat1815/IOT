import React, { useState } from 'react';
import { Switch, View } from 'react-native';
import { useLab } from '../../state';
import type { Schedule } from '../../types';
import { Body, Button, C, Card, Choice, Disclosure, Empty, F, FormError, Heading, IconTile, Input, Page, Small, Tag, confirm, run, s, weekdays } from '../../ui';

export default function Schedules() {
  const {schedules,busy,saveSchedule,deleteSchedule} = useLab();
  const [editing,setEditing] = useState<string|undefined>();
  const [show,setShow] = useState(false);
  const [hour,setHour] = useState('08:00');
  const [days,setDays] = useState([0,1,2,3,4,5,6]);
  const [grace,setGrace] = useState('30');
  const [enabled,setEnabled] = useState(true);
  const [errors,setErrors] = useState<Record<string,string>>({});
  function edit(row?: Schedule) {setErrors({});setEditing(row?.id);setHour(row?.hour||'08:00');setDays(row?.weekdays||[0,1,2,3,4,5,6]);setGrace(String(row?.grace_minutes||30));setEnabled(row?.enabled??true);setShow(true);}
  async function save() {
    const next:Record<string,string>={};
    if(!/^([01]\d|2[0-3]):[0-5]\d$/.test(hour)) next.hour='Giờ đo phải theo định dạng HH:mm, từ 00:00 đến 23:59.';
    if(!days.length) next.days='Chọn ít nhất một ngày lặp lại.';
    if(!/^\d+$/.test(grace)||Number(grace)<1||Number(grace)>1440) next.grace='Khoảng chờ phải từ 1 đến 1440 phút.';
    setErrors(next);
    if(Object.keys(next).length) return;
    try {await saveSchedule({hour,weekdays:[...days].sort((a,b)=>a-b),grace_minutes:Number(grace),enabled},editing);setShow(false);}
    catch(error) {setErrors({submit:(error as Error).message});}
  }
  return <Page title="Lịch đo của bạn" subtitle="Duy trì thói quen đo vào giờ phù hợp mỗi ngày.">
    <Button title="Thêm lịch đo" disabled={busy} onPress={()=>edit()}/>
    {show && <Card><Heading>{editing?'Sửa lịch đo':'Lịch đo mới'}</Heading><Input label="Giờ đo (HH:mm · UTC+7)" error={errors.hour} value={hour} onChangeText={setHour} keyboardType="numbers-and-punctuation" maxLength={5}/>
      <Small>Ngày lặp lại</Small><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{weekdays.map((d,i)=><Choice role="checkbox" label={d} key={d} selected={days.includes(i)} onPress={()=>setDays(old=>old.includes(i)?old.filter(x=>x!==i):[...old,i])}/>)}</View><FormError message={errors.days}/>
      <Input label="Khoảng chờ trước khi tính bỏ lịch (phút)" error={errors.grace} value={grace} onChangeText={setGrace} keyboardType="number-pad"/>
      <View style={s.row}><Body>Bật lịch</Body><Switch accessibilityLabel="Bật lịch mới" value={enabled} onValueChange={setEnabled} trackColor={{true:C.teal}}/></View>
      <FormError message={errors.submit}/>
      <Button title="Lưu lịch đo" disabled={busy} onPress={()=>run(save)}/><Button secondary title="Hủy chỉnh sửa" disabled={busy} onPress={()=>setShow(false)}/>
    </Card>}
    {!schedules.length && <Empty title="Chưa có lịch đo" detail="Thêm lịch đầu tiên và chọn khoảng chờ phù hợp."/>}
    {schedules.map(row=><Card key={row.id} style={{borderTopWidth:4,borderTopColor:row.enabled?C.teal:C.line}}><View style={s.row}><View style={{flexDirection:'row',gap:12,alignItems:'center',flex:1}}><IconTile name="calendar-outline"/><View style={{gap:2}}><Small>Giờ nhắc đo</Small><Heading><Body style={{fontFamily:F.medium,fontSize:32,lineHeight:42,fontVariant:['tabular-nums']}}>{row.hour}</Body></Heading></View></View><Switch accessibilityLabel={`Bật lịch ${row.hour}`} value={row.enabled} disabled={busy} onValueChange={value=>run(()=>saveSchedule({...row,enabled:value},row.id))} trackColor={{true:C.teal}}/></View><View style={{flexDirection:'row',flexWrap:'wrap',gap:6}}>{row.weekdays.map(d=><Tag key={d}>{weekdays[d]}</Tag>)}</View><Small>Khoảng chờ {row.grace_minutes} phút · Giờ Việt Nam</Small><View style={{flexDirection:'row',gap:10}}><View style={{flex:1}}><Button secondary title="Sửa" disabled={busy} onPress={()=>edit(row)}/></View><View style={{flex:1}}><Button secondary title="Xóa" disabled={busy} onPress={()=>confirm('Xóa lịch đo','Xóa lịch này và hủy các lời nhắc đang chờ của lịch?',()=>deleteSchedule(row.id))}/></View></View></Card>)}
    <Disclosure title="Lưu ý về lời nhắc"><Small>Lời nhắc không tự bắt đầu đo. Hãy đeo thiết bị và thực hiện phiên đo theo hướng dẫn.</Small><Small>Nếu đã đo nhưng tín hiệu kém, lịch được ghi nhận là cần đo lại thay vì bỏ lịch.</Small><Small>Khi hết khoảng chờ mà chưa có phiên đo, bạn sẽ nhận thông báo chưa hoàn thành lịch.</Small></Disclosure>
  </Page>;
}
