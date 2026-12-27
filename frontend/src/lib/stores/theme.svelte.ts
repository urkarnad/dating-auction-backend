export type Theme = 'light' | 'dark';

const KEY = 'theme';

class ThemeStore {
	current = $state<Theme>('light');

	init() {
		const saved = localStorage.getItem(KEY) as Theme | null;
		const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

		this.apply(saved ?? (prefersDark ? 'dark' : 'light'));
	}

	toggle() {
		this.apply(this.current === 'dark' ? 'light' : 'dark');
	}

	private apply(theme: Theme) {
		this.current = theme;
		document.documentElement.dataset.theme = theme;
		localStorage.setItem(KEY, theme);
	}
}

export const theme = new ThemeStore();
