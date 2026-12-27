import { request } from './client';
import type { Complaint, ComplaintTheme } from './types';

export const getComplaintThemes = () => request<ComplaintTheme[]>('/complaint-themes/');

export const getComplaintsList = () => request<Complaint[]>('/complaints/');

export const submitComplaint = (themeId: number, data: unknown) =>
	request<Complaint>(`/complaints/${themeId}/`, { method: 'POST', body: data });
