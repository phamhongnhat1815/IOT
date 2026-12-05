import React, { useEffect } from 'react';
import { Stack, router } from 'expo-router';
import { useFonts } from 'expo-font';
import { ActivityIndicator, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { Provider } from '../state';
import { attachNotificationNavigation } from '../notifications';
import { C } from '../ui';

export default function Root() {
  const [fontsLoaded, fontError] = useFonts({
    BeVietnamPro: require('../../assets/fonts/BeVietnamPro-Regular.ttf'),
    BeVietnamProMedium: require('../../assets/fonts/BeVietnamPro-Medium.ttf'),
  });
  useEffect(()=>attachNotificationNavigation(()=>router.push('/alerts')),[]);
  if (!fontsLoaded && !fontError) return <View style={{flex:1,justifyContent:'center',backgroundColor:C.bg}}><ActivityIndicator color={C.teal}/></View>;
  return <SafeAreaProvider><Provider><SafeAreaView style={{flex:1,backgroundColor:C.bg}} edges={['top','left','right']}>
    <StatusBar style="dark"/><Stack screenOptions={{headerShown:false}}><Stack.Screen name="(tabs)"/></Stack>
  </SafeAreaView></Provider></SafeAreaProvider>;
}
