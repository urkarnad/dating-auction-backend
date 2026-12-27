import { request } from './client';
import type { Gender, Named, Role, Year } from './types';

export const getFaculties = () => request<Named[]>('/faculties/');
export const getMajors = (faculty?: number) => request<Named[]>('/majors/', { params: { faculty } });
export const getRoles = () => request<Role[]>('/roles/');
export const getYears = () => request<Year[]>('/years/');
export const getGenders = () => request<Gender[]>('/genders/');
