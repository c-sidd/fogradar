import { useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { SetupScreen } from '../screens/SetupScreen';
import { Setup } from '../types/protocol';
import { ui } from '../theme';
export default function App() {
  const [setup, setSetup] = useState<Setup>({
    baseUrl: process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8000',
    vehicleType: 'car',
    radius: 500,
    environment: 'live',
  });
  return (
    <SafeAreaProvider>
      <SafeAreaView style={ui.screen}>
        <StatusBar style="light" />
        <SetupScreen
          setup={setup}
          onChange={setSetup}
          onStart={() => {}}
          busy={false}
          message="Session networking is being implemented in the next stage."
        />
      </SafeAreaView>
    </SafeAreaProvider>
  );
}
