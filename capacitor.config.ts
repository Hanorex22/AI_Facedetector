import { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.aispectacle.advisor',
  appName: 'AI Spectacle Advisor',
  webDir: 'frontend/out',
  server: {
    androidScheme: 'https',
    cleartext: true,
    // When testing on physical mobile device over LAN, set your PC's IP here:
    // url: 'http://192.168.1.100:3000',
  },
  plugins: {
    SplashScreen: {
      launchShowDuration: 2200,
      launchAutoHide: true,
      backgroundColor: '#0B0F17',
      androidSplashResourceName: 'splash',
      androidScaleType: 'CENTER_CROP',
      showSpinner: true,
      spinnerColor: '#D4AF37',
    },
  },
};

export default config;
