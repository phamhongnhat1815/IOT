import { Platform } from 'react-native';
import Constants from 'expo-constants';
import * as Device from 'expo-device';
import * as SecureStore from 'expo-secure-store';
import { request } from './api';
import type { Settings } from './types';

const TOKEN_KEY = 'signal-lab-push-token';
const supported = () => Platform.OS === 'android' && Constants.executionEnvironment !== 'storeClient';

export async function enablePush(settings: Settings) {
  if (settings.mode !== 'live') throw new Error('Kết nối API thật trước khi đăng ký thông báo.');
  if (!supported()) throw new Error('Thông báo đẩy cần bản Android development/APK; Expo Go chỉ dùng để thử giao diện.');
  if (!Device.isDevice) throw new Error('Hãy đăng ký thông báo trên điện thoại Android thật.');
  const projectId = Constants.easConfig?.projectId || Constants.expoConfig?.extra?.eas?.projectId;
  if (!projectId) throw new Error('Chưa cấu hình EAS projectId và FCM. Xem hướng dẫn mobile/README.md.');
  const Notifications = await import('expo-notifications');
  await Notifications.setNotificationChannelAsync('care-alerts', {name:'Cảnh báo người thân', importance: Notifications.AndroidImportance.HIGH, vibrationPattern:[0,250,150,250], sound:'default'});
  let permission = await Notifications.getPermissionsAsync();
  if (permission.status !== 'granted') permission = await Notifications.requestPermissionsAsync();
  if (permission.status !== 'granted') throw new Error('Chưa được cấp quyền thông báo. Bạn có thể bật trong cài đặt Android.');
  const token = (await Notifications.getExpoPushTokenAsync({projectId})).data;
  // Persist before registration so a failed network response can still be unregistered safely.
  await SecureStore.setItemAsync(TOKEN_KEY, token);
  await request(settings,'/push-token','POST',{token});
}

export async function disablePush(settings: Settings) {
  if (Platform.OS === 'web') return;
  const token = await SecureStore.getItemAsync(TOKEN_KEY);
  if (token && settings.mode === 'live') await request(settings,'/push-token','DELETE',{token});
  await SecureStore.deleteItemAsync(TOKEN_KEY);
}

export function attachNotificationNavigation(open:()=>void) {
  let subscription: {remove:()=>void}|undefined;
  let disposed = false;
  if (supported()) {
    void import('expo-notifications').then(async Notifications=>{
      if (disposed) return;
      Notifications.setNotificationHandler({handleNotification:async()=>({shouldPlaySound:true, shouldSetBadge:false, shouldShowBanner:true, shouldShowList:true})});
      subscription = Notifications.addNotificationResponseReceivedListener(()=>open());
      const last = await Notifications.getLastNotificationResponseAsync();
      if (last && !disposed) {open(); await Notifications.clearLastNotificationResponseAsync();}
    }).catch(()=>{});
  }
  return ()=>{disposed=true;subscription?.remove();};
}
