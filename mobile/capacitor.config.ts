import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'ai.croix.learning',
  appName: 'Croix',
  webDir: '../apps/web/dist',
  server: {
    androidScheme: 'https'
  },
  backgroundColor: '#091413'
};

export default config;
