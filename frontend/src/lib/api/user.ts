import { request } from './client';
import type { User } from './types';

export const getCurrentUser = () => request<User>('/profile');

export const registerUser = (data: unknown) =>
	request<{ access: string; refresh?: string; user?: User }>('/register/', {
		method: 'POST',
		body: data
	});

export const loginUser = (data: { email: string; password: string }) =>
	request<{ access: string; refresh?: string; user?: User }>('/login/', {
		method: 'POST',
		body: data
	});

export const logoutUser = () => request<unknown>('/logout/', { method: 'POST' });

export const updateProfile = (data: unknown) =>
	request<User>('/profile/', { method: 'PATCH', body: data });
