import { request } from './client';
import type { Bid } from './types';

export const getMyBids = (status?: string) => request<Bid[]>('/mybids/', { params: { status } });
