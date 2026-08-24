import {
  ConfirmationResult,
  User as FirebaseUser,
  getAuth,
  onAuthStateChanged,
  signInWithPhoneNumber,
  signOut,
  updateProfile,
} from '@react-native-firebase/auth';

import api from '../api/client';
import { User } from '../../types';

let confirmation: ConfirmationResult | null = null;

export const normalizeKenyanPhone = (value: string): string => {
  const digits = value.replace(/\D/g, '').trim();
  if (!digits) throw new Error('Phone number is required.');
  const normalized = digits.startsWith('0') ? `254${digits.slice(1)}` : digits.startsWith('+254') ? digits.slice(1) : digits;
  if (!normalized.startsWith('254') || normalized.length !== 12) throw new Error('Use a valid Kenyan phone number, e.g. 0712345678.');
  return `+${normalized}`;
};

const toUser = (firebaseUser: FirebaseUser): User => ({
  id: firebaseUser.uid,
  firebase_uid: firebaseUser.uid,
  phone: firebaseUser.phoneNumber ?? '',
  name: firebaseUser.displayName ?? undefined,
  role: 'enumerator',
});

export const requestOtp = async (phone: string) => {
  confirmation = await signInWithPhoneNumber(getAuth(), normalizeKenyanPhone(phone));
};

/** Phone authentication is registration and login: Firebase creates a new user when needed. */
export const verifyOtp = async (_phone: string, otp: string, name?: string): Promise<User> => {
  if (!confirmation) throw new Error('Request a verification code first.');
  const credential = await confirmation.confirm(otp.trim());
  const firebaseUser = credential.user;
  if (name?.trim() && firebaseUser.displayName !== name.trim()) await updateProfile(firebaseUser, { displayName: name.trim() });
  const token = await firebaseUser.getIdToken();
  await api.post('/api/v1/auth/firebase/', undefined, { headers: { Authorization: `Bearer ${token}` } });
  confirmation = null;
  return toUser(getAuth().currentUser ?? firebaseUser);
};

export const getStoredUser = async (): Promise<User | null> => {
  const firebaseUser = getAuth().currentUser;
  return firebaseUser ? toUser(firebaseUser) : null;
};

export const getFirebaseIdToken = async (forceRefresh = false): Promise<string | null> => {
  const firebaseUser = getAuth().currentUser;
  return firebaseUser ? firebaseUser.getIdToken(forceRefresh) : null;
};

export const onFirebaseAuthStateChanged = (listener: (user: User | null) => void) =>
  onAuthStateChanged(getAuth(), (firebaseUser) => listener(firebaseUser ? toUser(firebaseUser) : null));

export const logout = async () => {
  confirmation = null;
  await signOut(getAuth());
};

export const registerUser = requestOtp;
export const loginUser = requestOtp;
export const getCurrentUser = getStoredUser;
