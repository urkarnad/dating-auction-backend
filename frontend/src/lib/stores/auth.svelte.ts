import { goto } from '$app/navigation';
import { getCurrentUser, logoutUser } from '$lib/api/user';
import type { User } from '$lib/api/types';

class Auth {
	user = $state<User | null>(null);
	loading = $state(true);

	get isAuthenticated() {
		return this.user !== null;
	}

	async init() {
		const token = localStorage.getItem('access_token');
		if (!token) {
			this.loading = false;
			return;
		}

		try {
			this.user = await getCurrentUser();
			localStorage.setItem('user_id', String(this.user.id));
		} catch {
			this.clear();
		} finally {
			this.loading = false;
		}
	}

	setSession(tokens: { access: string; refresh?: string | null }, user: User) {
		localStorage.setItem('access_token', tokens.access);
		if (tokens.refresh) localStorage.setItem('refresh_token', tokens.refresh);
		localStorage.setItem('user_id', String(user.id));
		this.user = user;
	}

	clear() {
		localStorage.removeItem('access_token');
		localStorage.removeItem('refresh_token');
		localStorage.removeItem('user_id');
		this.user = null;
	}

	async logout() {
		try {
			await logoutUser();
		} catch {
			// server-side logout is best-effort; the local session goes either way
		}
		this.clear();
		await goto('/login');
	}
}

export const auth = new Auth();
