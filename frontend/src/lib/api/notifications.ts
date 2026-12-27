import { request } from './client';

export const enableEmail = () =>
	request<{ email: string }>('/notifications/email/', { method: 'POST' });

export const disableEmail = () => request<null>('/notifications/email/', { method: 'DELETE' });
