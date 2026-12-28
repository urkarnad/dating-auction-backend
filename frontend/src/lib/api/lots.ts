import { request } from './client';
import type { Lot, OfflineNotice, Paginated } from './types';

export type LotQuery = {
	page?: number;
	search?: string;
	sort?: string;
	faculty?: string;
	gender?: string;
	year?: string;
	role?: string;
	has_photo?: string;
};

export const getLots = (params: LotQuery = {}) =>
	request<Paginated<Lot> | Lot[]>('/', { params });

export const getLotById = (id: string | number) => request<Lot>(`/lots/${id}/`);

export const getOfflineNotice = () => request<OfflineNotice>('/offline/');

export const getMyLot = () => request<Lot>('/mylot/');

export const createMyLot = (data: unknown) =>
	request<Lot>('/mylot/', { method: 'POST', body: data });

export const updateMyLot = (data: unknown) =>
	request<Lot>('/mylot/', { method: 'PATCH', body: data });

// the same POST /mylot/ endpoint takes comments and replies on your own lot
export const addMyLotComment = (data: unknown) =>
	request<unknown>('/mylot/', { method: 'POST', body: data });

export const addCommentOrBid = (lotId: string | number, data: unknown) =>
	request<unknown>(`/lots/${lotId}/`, { method: 'POST', body: data });

export const deleteLot = (id: number) => request<null>(`/lots/${id}/`, { method: 'DELETE' });

export const deleteComment = (id: number) =>
	request<null>(`/comments/${id}/`, { method: 'DELETE' });

export const uploadLotPhoto = (files: File | File[]) => {
	const form = new FormData();
	for (const file of Array.isArray(files) ? files : [files]) form.append('photo', file);
	return request<unknown>('/mylot/upload-photo/', { method: 'POST', body: form });
};

export const deleteLotPhoto = (photoId: number) =>
	request<unknown>('/mylot/upload-photo/', { method: 'DELETE', body: { photo_id: photoId } });

export const uploadProfilePhoto = (file: File) => {
	const form = new FormData();
	form.append('photo', file);
	return request<unknown>('/profile/upload-photo/', { method: 'POST', body: form });
};

export const deleteProfilePhoto = () =>
	request<unknown>('/profile/upload-photo/', { method: 'DELETE' });

export const uploadLotBackground = (file: File) => {
	const form = new FormData();
	form.append('background', file);
	return request<{ background_image: string }>('/mylot/background/', {
		method: 'POST',
		body: form
	});
};

export const deleteLotBackground = () =>
	request<unknown>('/mylot/background/', { method: 'DELETE' });
