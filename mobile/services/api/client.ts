import axios, { AxiosError, AxiosRequestConfig } from 'axios';
import { getFirebaseIdToken } from '../auth/auth';

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || 'http://192.168.137.158:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(async (config) => {
  const token = await getFirebaseIdToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      // Firebase owns token refresh and session persistence. Do not clear the
      // authenticated session for a transient Django/API error.
    }
    return Promise.reject(error);
  },
);

export const getAccessToken = () => getFirebaseIdToken();
export default api;
