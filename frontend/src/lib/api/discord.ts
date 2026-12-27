import { request } from './client';

export const getDiscordUrl = () => request<{ url: string }>('/discord/connect/');

export const finishDiscord = (code: string, state: string) =>
	request<{ discord_id: string; message_sent: boolean }>('/discord/connect/', {
		method: 'POST',
		body: { code, state }
	});

export const disconnectDiscord = () => request<null>('/discord/connect/', { method: 'DELETE' });
