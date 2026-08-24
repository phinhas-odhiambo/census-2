import * as Location from 'expo-location';

export type GpsLocation = {
  latitude: number;
  longitude: number;
  accuracy_m: number;
  accuracy_status: AccuracyStatus;
  timestamp: string;
  source: 'GPS' | 'NETWORK' | 'MANUAL';
};

export type AccuracyStatus = 'good' | 'fair' | 'poor';

export const requestLocationPermission = async () => {
  const { status } = await Location.requestForegroundPermissionsAsync();
  return status === 'granted';
};

export const getCurrentLocation = async (): Promise<GpsLocation | null> => {
  const hasPermission = await requestLocationPermission();
  if (!hasPermission) return null;

  const result = await Location.getCurrentPositionAsync({
    accuracy: Location.Accuracy.High,
  });

  return {
    latitude: result.coords.latitude,
    longitude: result.coords.longitude,
    accuracy_m: result.coords.accuracy ?? 0,
    accuracy_status: classifyGpsAccuracy(result.coords.accuracy ?? 0),
    timestamp: new Date(result.timestamp).toISOString(),
    source: 'GPS',
  };
};

export const classifyGpsAccuracy = (accuracy: number): AccuracyStatus =>
  accuracy <= 10 ? 'good' : accuracy <= 15 ? 'fair' : 'poor';
