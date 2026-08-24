# Census Mobile App

This Expo/React Native app is a citizen self-enumeration client for the existing Django backend.

## Backend API

Set the backend URL in the mobile .env file:

EXPO_PUBLIC_API_URL=http://192.168.1.15:8000

On a physical Android device, do not use localhost. Use the computer LAN IP address or a reachable backend host.

## Auth flow

- Request OTP with a Kenyan phone number
- Normalize to +2547XXXXXXXX
- Verify OTP against /api/v1/auth/verify-otp/
- Store access and refresh tokens with expo-secure-store

## Offline-first approach

- Local SQLite database stores draft household data and sync queue rows
- Offline submissions are queued and flushed when connectivity returns
- Server synchronization uses the existing Django /api/v1/sync/ contract
