export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export class ApiError extends Error {
	status: number;
	data: unknown;

	constructor(status: number, data: unknown, message: string) {
		super(message);
		this.status = status;
		this.data = data;
	}
}

// backend field name -> the label the forms use
const FIELD_LABELS: Record<string, string> = {
	email: 'email',
	password: 'пароль',
	confirm_password: 'підтвердження пароля',
	first_name: "ім'я",
	last_name: 'прізвище',
	faculty: 'факультет',
	major: 'спеціальність',
	year: 'курс',
	gender: 'стать',
	role: 'роль',
	description: 'опис',
	facebook: 'facebook',
	facebook_url: 'facebook',
	instagram: 'instagram',
	instagram_url: 'instagram',
	soundcloud: 'soundcloud',
	soundcloud_url: 'soundcloud',
	discord_id: 'discord',
	amount: 'ставка',
	text: 'текст',
	theme: 'тема'
};

function collectMessages(value: unknown): string[] {
	if (typeof value === 'string') return value ? [value] : [];
	if (Array.isArray(value)) return value.flatMap(collectMessages);
	if (value && typeof value === 'object') return Object.values(value).flatMap(collectMessages);
	return [];
}

// DRF sends either { detail } or { field: [messages], non_field_errors: [messages] }
function readError(data: unknown): string | null {
	if (!data || typeof data !== 'object') return null;
	if (Array.isArray(data)) return collectMessages(data).join(' ') || null;

	const d = data as Record<string, unknown>;
	if (typeof d.detail === 'string') return d.detail;

	const parts = Object.entries(d).flatMap(([field, value]) => {
		const text = collectMessages(value).join(' ');
		if (!text) return [];
		return field === 'non_field_errors' ? [text] : [`${FIELD_LABELS[field] ?? field}: ${text}`];
	});
	return parts.join(' ') || null;
}

type Options = {
	method?: string;
	body?: unknown;
	params?: Record<string, string | number | boolean | undefined | null>;
};

export async function request<T>(path: string, options: Options = {}): Promise<T> {
	const { method = 'GET', body, params } = options;

	const url = new URL(path.replace(/^\//, ''), API_URL.replace(/\/?$/, '/'));
	for (const [key, value] of Object.entries(params ?? {})) {
		if (value !== undefined && value !== null && value !== '') {
			url.searchParams.set(key, String(value));
		}
	}

	const headers: Record<string, string> = {};
	const token = localStorage.getItem('access_token');
	if (token) headers.Authorization = `Bearer ${token}`;

	const isFormData = body instanceof FormData;
	if (body !== undefined && !isFormData) headers['Content-Type'] = 'application/json';

	// auth is JWT Bearer only; sending cookies would make DRF's SessionAuthentication
	// pick up a stale admin session and enforce CSRF on every write
	const response = await fetch(url, {
		method,
		headers,
		credentials: 'omit',
		body: isFormData ? body : body !== undefined ? JSON.stringify(body) : undefined
	});

	const text = await response.text();
	const data = text ? safeParse(text) : null;

	if (!response.ok) {
		throw new ApiError(
			response.status,
			data,
			readError(data) ?? `Запит не вдався (${response.status})`
		);
	}

	return data as T;
}

function safeParse(text: string): unknown {
	try {
		return JSON.parse(text);
	} catch {
		return text;
	}
}
