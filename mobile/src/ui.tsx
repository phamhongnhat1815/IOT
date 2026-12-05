import React, { useState } from 'react';
import { ActivityIndicator, Alert, Platform, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useLab } from './state';
import type { Measurement } from './types';

export const C = {ink:'#172d3a',muted:'#526675',teal:'#126b70',mint:'#e7f3f2',bg:'#f4f7fa',line:'#e0e8ef',white:'#ffffff',amber:'#80520e',amberBg:'#fff4df',red:'#ad353b',redBg:'#fff0f0',dark:'#173b4a',lime:'#bdebe3',blue:'#28678c',blueBg:'#edf4fb',peach:'#fbefe5'};
export const F = {regular:'BeVietnamPro',medium:'BeVietnamProMedium'};
export const formatTime = (value?:string|null) => value ? new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Bangkok',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(value)) : 'Chưa có dữ liệu';
export const careLabels = {open:'Cần tiếp nhận',accepted:'Đang hỗ trợ',closed:'Đã kết thúc'};
export const noticeLabels:Record<string,string> = {measurement_due:'Đến giờ đo',measurement_missed:'Bỏ lịch đo',threshold:'Vượt ngưỡng'};
export const mqttLabels:Record<string,string> = {pending:'Chờ gửi',published:'Broker đã nhận; chờ ESP32',confirmed:'ESP32 đã xác nhận lời nhắc',expired:'Hết hạn, chưa có xác nhận',cancelled:'Đã hủy lời nhắc',not_required:'Thông báo trên ứng dụng'};
export const weekdays = ['T2','T3','T4','T5','T6','T7','CN'];

export function Icon({name,size=22,color=C.teal}:{name:React.ComponentProps<typeof Ionicons>['name'];size?:number;color?:import('react-native').ColorValue}) {return <Ionicons name={name} size={size} color={typeof color==='string'?color:C.teal}/>;}
export function Body({children,style}:{children:React.ReactNode;style?:object}) {return <Text style={[s.body,style]}>{children}</Text>;}
export function Small({children,style}:{children:React.ReactNode;style?:object}) {return <Text style={[s.small,style]}>{children}</Text>;}
export function Heading({children}:{children:React.ReactNode}) {return <Text accessibilityRole="header" style={s.heading}>{children}</Text>;}
export function Card({children,style}:{children:React.ReactNode;style?:object}) {return <View style={[s.card,style]}>{children}</View>;}
export function Disclosure({title,summary,children,defaultOpen=false}:{title:string;summary?:string;children:React.ReactNode;defaultOpen?:boolean}) {
  const [open,setOpen]=useState(defaultOpen);
  return <View style={s.disclosure}><Pressable accessibilityRole="button" accessibilityLabel={title} accessibilityState={{expanded:open}} onPress={()=>setOpen(!open)} style={({pressed})=>({minHeight:48,padding:14,opacity:pressed?.7:1,gap:4})}><View style={s.row}><Text style={[s.emptyTitle,{flex:1}]}>{title}</Text><Icon name={open?'chevron-up':'chevron-down'} size={18} color={C.muted}/></View>{summary&&<Small>{summary}</Small>}</Pressable>{open&&<View style={{paddingHorizontal:14,paddingBottom:16,gap:12}}>{children}</View>}</View>;
}
export function IconTile({name,color=C.teal,background=C.mint,size=42}:{name:React.ComponentProps<typeof Ionicons>['name'];color?:string;background?:string;size?:number}) {
  return <View style={{width:size,height:size,borderRadius:size*.32,backgroundColor:background,alignItems:'center',justifyContent:'center'}}><Icon name={name} color={color} size={size*.5}/></View>;
}
export function Tag({children,tone='neutral'}:{children:React.ReactNode;tone?:'neutral'|'amber'|'red'|'green'}) {
  const colors={neutral:[C.mint,C.muted],amber:[C.amberBg,C.amber],red:[C.redBg,C.red],green:[C.mint,C.teal]}[tone];
  return <View style={[s.tag,{backgroundColor:colors[0]}]}><Text style={[s.small,{fontFamily:F.medium,color:colors[1]}]}>{children}</Text></View>;
}
export function Choice({label,selected,onPress,role='button'}:{label:string;selected:boolean;onPress:()=>void;role?:'button'|'radio'|'checkbox'}) {
  return <Pressable accessibilityRole={role} accessibilityLabel={label} accessibilityState={role==='radio'?{selected}:role==='checkbox'?{checked:selected}:{selected}} onPress={onPress}
    style={({pressed})=>[s.choice,selected&&s.choiceSelected,{opacity:pressed?.75:1}]}><Text style={[s.choiceText,selected&&{color:C.teal,fontFamily:F.medium}]}>{label}</Text></Pressable>;
}
export function Button({title,onPress,disabled=false,secondary=false,danger=false,testID}:{title:string;onPress:()=>void;disabled?:boolean;secondary?:boolean;danger?:boolean;testID?:string}) {
  const [hovered,setHovered]=useState(false);
  return <Pressable accessibilityRole="button" accessibilityLabel={title} accessibilityState={{disabled}} testID={testID} onPress={onPress} disabled={disabled} onHoverIn={()=>setHovered(true)} onHoverOut={()=>setHovered(false)}
    style={({pressed})=>[s.button,secondary&&s.secondary,danger&&{backgroundColor:C.red,borderColor:C.red},{opacity:disabled?.45:1,transform:[{translateY:pressed?1:hovered&&!disabled?-1:0},{scale:pressed?.985:1}]}]}>
    <Text style={[s.buttonText,secondary&&{color:C.teal}]}>{title}</Text></Pressable>;
}
export function Input({label,error,...props}:React.ComponentProps<typeof TextInput>&{label:string;error?:string}) {
  const [focused,setFocused]=useState(false);
  return <View style={{gap:8}}><Text style={s.inputLabel}>{label}</Text><TextInput {...props} accessibilityLabel={label} aria-invalid={!!error} placeholderTextColor="#77847c"
    onFocus={event=>{setFocused(true);props.onFocus?.(event);}} onBlur={event=>{setFocused(false);props.onBlur?.(event);}}
    style={[s.input,focused&&{borderColor:C.teal,borderWidth:2,paddingHorizontal:13},!!error&&{borderColor:C.red},props.style]}/>
    {!!error&&<Small style={{color:C.red}}>{error}</Small>}</View>;
}
export function FormError({message}:{message:string}) {return message?<Text accessibilityRole="alert" accessibilityLiveRegion="polite" style={[s.small,{color:C.red}]}>{message}</Text>:null;}
export function Empty({title,detail}:{title:string;detail:string}) {return <Card style={{backgroundColor:'transparent',borderStyle:'dashed'}}><View style={s.row}><Icon name="file-tray-outline" color={C.muted}/><View style={{flex:1,gap:6}}><Text style={s.emptyTitle}>{title}</Text><Small>{detail}</Small></View></View></Card>;}
export function run(action:()=>Promise<unknown>) {void action().catch(e=>Alert.alert('Chưa thực hiện được',e instanceof Error?e.message:'Thử lại sau.'));}
export function confirm(title:string,detail:string,action:()=>Promise<unknown>) {
  if(Platform.OS==='web'){if(globalThis.confirm(detail))run(action);return;}
  Alert.alert(title,detail,[{text:'Quay lại',style:'cancel'},{text:'Xác nhận',onPress:()=>run(action)}]);
}

export function Page({title,subtitle,children,requiresDevice=true}:{title:string;subtitle:string;children:React.ReactNode;requiresDevice?:boolean}) {
  const {settings,busy,error,updated,refresh,ready}=useLab();
  return <ScrollView style={s.page} contentContainerStyle={s.pageContent} keyboardShouldPersistTaps="handled" refreshControl={<RefreshControl refreshing={busy} onRefresh={()=>run(refresh)} tintColor={C.teal}/>}>
    <View style={s.pageHeader}><View style={s.row}><View style={{flexDirection:'row',alignItems:'center',gap:9}}><IconTile name="pulse" color={C.white} background={C.teal} size={30}/><Text style={s.brand}>SIGNAL LAB</Text></View>{settings.mode==='live'&&<Tag>{settings.device}</Tag>}</View>
      <View style={{gap:6}}><Text accessibilityRole="header" style={s.title}>{title}</Text><Small>{subtitle}</Small></View>
      {settings.mode==='live'&&<Small>Cập nhật: {formatTime(updated)}</Small>}
    </View>
    {!!error&&<Card style={{backgroundColor:C.amberBg}}><Body style={{color:C.amber}}>{error}</Body><Small>Chưa cập nhật được dữ liệu mới. Kiểm tra thời gian cập nhật trước khi sử dụng kết quả.</Small><Button secondary title="Thử kết nối lại" onPress={()=>run(refresh)} disabled={busy}/></Card>}
    {!ready?<ActivityIndicator color={C.teal}/>:requiresDevice&&settings.mode!=='live'?<Card><IconTile name="watch-outline" size={48}/><Heading>Kết nối thiết bị của bạn</Heading><Body>Chưa có dữ liệu. Kết nối thiết bị để xem chỉ số, quản lý lịch đo và nhận cảnh báo.</Body><Button title="Kết nối thiết bị" onPress={()=>router.push('/settings')}/></Card>:children}
  </ScrollView>;
}

export function Measurements({value,limits={}}:{value:Measurement|null;limits?:Record<string,{enabled:boolean;low:number;high:number}>}) {
  const metrics=[{key:'bpm',label:'Nhịp mạch',unit:'bpm',value:value?.bpm,icon:'pulse-outline' as const},{key:'spo2',label:'SpO₂ ước tính',unit:'%',value:value?.spo2,icon:'water-outline' as const},{key:'object_temp',label:'Nhiệt độ bề mặt',unit:'°C',value:value?.object_temp,icon:'thermometer-outline' as const}];
  return <View style={{gap:12}}><View style={s.metricGrid}>{metrics.map((m,i)=>{
    const valid=m.value!==null&&m.value!==undefined;
    const rule=limits[m.key];
    const warning=valid&&rule?.enabled&&(m.key!=='object_temp'||value?.temperature_stable)&&(m.value!<rule.low||m.value!>rule.high);
    const featured=i===0;
    const dark=featured&&valid&&!warning;
    const ink=dark?C.white:warning?C.amber:C.ink;
    const accent=warning?C.amber:!valid?C.muted:i===1?C.blue:i===2?'#9a5722':C.teal;
    return <View key={m.key} style={[s.metricCard,{width:featured?'100%':'47%',flexGrow:featured?0:1,padding:14,flexDirection:featured?'row':'column',flexWrap:featured?'wrap':'nowrap',alignItems:featured?'center':'stretch',backgroundColor:dark?C.dark:warning?C.amberBg:C.white,borderColor:dark?C.dark:warning?'#eed7af':C.line}]}>
      <View style={[s.row,{gap:8},featured&&{flex:1}]}>{featured&&<IconTile name={m.icon} size={36} color={dark?C.lime:accent} background={dark?'#285143':C.mint}/>}<Text style={[s.metricLabel,{color:ink,flex:1},!featured&&{fontSize:13,lineHeight:20}]}>{m.label}</Text>{!featured&&<Icon name={m.icon} size={18} color={accent}/>}</View>
      <View style={{flexDirection:'row',alignItems:'baseline',gap:6}}><Text style={[s.metricValue,{fontSize:featured?42:32,lineHeight:featured?54:42,color:ink}]}>{valid?m.value!.toFixed(m.key==='bpm'?0:1):'—'}</Text>{valid&&<Small style={{color:dark?'#d8e8e0':C.muted}}>{m.unit}</Small>}</View>
      {!valid&&<Small style={{color:C.amber}}>Chưa có kết quả · {!value?'Chưa nhận phiên đo.':value.reasons[0]||'Tín hiệu chưa đủ chất lượng.'}</Small>}
      {warning&&<Small style={{color:C.amber}}>Ngoài ngưỡng {rule.low}–{rule.high}</Small>}
    </View>;
  })}</View><Small>SpO₂ chưa hiệu chuẩn · Nhiệt độ bề mặt.</Small>
    {value&&!value.temperature_stable&&value.object_temp!==null&&<Tag tone="amber">Nhiệt độ chưa ổn định; cần kiểm tra phép đo</Tag>}
    {value&&value.reasons.length>0&&<Card style={{backgroundColor:C.amberBg}}>{value.reasons.map((r,i)=><Small key={i} style={{color:C.amber}}>{r}</Small>)}</Card>}
  </View>;
}

export const s=StyleSheet.create({
  page:{flex:1,backgroundColor:C.bg},pageContent:{padding:20,paddingTop:24,paddingBottom:32,gap:24,width:'100%',maxWidth:760,alignSelf:'center'},
  pageHeader:{gap:18,paddingBottom:4},brand:{fontFamily:F.medium,fontSize:11,lineHeight:18,color:C.muted,letterSpacing:1.6},
  title:{fontFamily:F.medium,fontSize:30,lineHeight:42,color:C.ink,letterSpacing:-1},heading:{fontFamily:F.medium,fontSize:17,lineHeight:26,color:C.ink,flexShrink:1},
  body:{fontFamily:F.regular,fontSize:16,lineHeight:25,color:C.ink},small:{fontFamily:F.regular,fontSize:13,lineHeight:21,color:C.muted},
  card:{backgroundColor:C.white,padding:18,borderRadius:20,borderWidth:1,borderColor:C.line,gap:14},tag:{paddingHorizontal:10,paddingVertical:4,borderRadius:8,alignSelf:'flex-start',flexShrink:1},
  button:{backgroundColor:C.teal,borderWidth:1,borderColor:C.teal,borderRadius:14,paddingHorizontal:16,paddingVertical:12,minHeight:48,justifyContent:'center',alignItems:'center'},secondary:{backgroundColor:C.white,borderColor:C.line},buttonText:{fontFamily:F.medium,color:C.white,fontSize:14,lineHeight:22,textAlign:'center',flexShrink:1},
  inputLabel:{fontFamily:F.medium,fontSize:13,lineHeight:21,color:C.ink},input:{fontFamily:F.regular,borderWidth:1,borderColor:C.line,backgroundColor:C.bg,borderRadius:12,minHeight:52,paddingHorizontal:14,paddingVertical:12,color:C.ink,fontSize:16},
  row:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:12},
  choice:{minHeight:44,paddingHorizontal:14,paddingVertical:11,alignItems:'center',justifyContent:'center',borderWidth:1,borderColor:C.line,backgroundColor:C.white,borderRadius:12,flexShrink:1},choiceSelected:{backgroundColor:C.mint,borderColor:'#a9beb2'},choiceText:{fontFamily:F.regular,fontSize:13,lineHeight:20,color:C.muted},emptyTitle:{fontFamily:F.medium,fontSize:15,lineHeight:23,color:C.ink},
  disclosure:{backgroundColor:C.white,borderWidth:1,borderColor:C.line,borderRadius:16,overflow:'hidden'},metricGrid:{flexDirection:'row',flexWrap:'wrap',gap:10},metricCard:{padding:14,borderRadius:16,borderWidth:1,gap:6},metricLabel:{fontFamily:F.medium,fontSize:14,lineHeight:22,color:C.ink},metricValue:{fontFamily:F.medium,color:C.ink,fontVariant:['tabular-nums'],letterSpacing:-1.5},
});
