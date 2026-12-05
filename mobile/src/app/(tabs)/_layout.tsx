import React from 'react';
import { Text, View } from 'react-native';
import { Tabs } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Icon, C, F } from '../../ui';
import { useLab } from '../../state';

export default function Layout() {
  const {overview} = useLab();
  const insets = useSafeAreaInsets();
  const count = overview?.alerts.filter(a=>a.care_status==='open').length || 0;
  const tabIcon=(name:React.ComponentProps<typeof Icon>['name'],color:React.ComponentProps<typeof Icon>['color'],focused:boolean)=><View style={{width:44,height:30,borderRadius:10,alignItems:'center',justifyContent:'center',backgroundColor:focused?C.teal:'transparent'}}><Icon name={name} size={20} color={focused?C.white:color}/></View>;
  return <Tabs screenOptions={{headerShown:false,tabBarActiveTintColor:C.teal,tabBarInactiveTintColor:C.muted,
    tabBarLabelPosition:'below-icon',tabBarLabel:({color,children})=><Text style={{fontFamily:F.medium,fontSize:11,letterSpacing:-.3,lineHeight:18,color,textAlign:'center',alignSelf:'stretch',marginHorizontal:-5,marginTop:3}}>{children}</Text>,
    tabBarStyle:{backgroundColor:C.white,borderTopWidth:0,height:72,paddingTop:7,paddingBottom:8,width:'94%',maxWidth:736,alignSelf:'center',marginBottom:Math.max(12,insets.bottom),borderRadius:24,boxShadow:'0px 4px 24px rgba(17,57,43,0.09)'},tabBarItemStyle:{paddingTop:0,paddingHorizontal:0}}}>
    <Tabs.Screen name="index" options={{title:'Tổng quan',tabBarIcon:({color,focused})=>tabIcon('grid-outline',color,focused)}}/>
    <Tabs.Screen name="alerts" options={{title:'Cảnh báo',tabBarBadge:count||undefined,tabBarBadgeStyle:{backgroundColor:C.red},tabBarIcon:({color,focused})=>tabIcon('notifications-outline',color,focused)}}/>
    <Tabs.Screen name="health" options={{title:'Sức khỏe',tabBarIcon:({color,focused})=>tabIcon('pulse-outline',color,focused)}}/>
    <Tabs.Screen name="schedules" options={{title:'Lịch đo',tabBarIcon:({color,focused})=>tabIcon('calendar-outline',color,focused)}}/>
    <Tabs.Screen name="settings" options={{title:'Cài đặt',tabBarIcon:({color,focused})=>tabIcon('options-outline',color,focused)}}/>
  </Tabs>;
}
