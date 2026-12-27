<script lang="ts">
	import { page } from '$app/state';
	import { API_URL } from '$lib/api/client';
	import { auth } from '$lib/stores/auth.svelte';
	import { theme } from '$lib/stores/theme.svelte';
	import Logo from './Logo.svelte';

	const authedLinks = [
		{ href: '/', label: 'аукціон' },
		{ href: '/mylot', label: 'мій лот' },
		{ href: '/mybids', label: 'мої ставки' },
		{ href: '/profile', label: 'профіль' },
		{ href: '/rules', label: 'правила' }
	];

	const guestLinks = [
		{ href: '/rules', label: 'правила' },
		{ href: '/contacts', label: "зворотній зв'язок" }
	];

	const links = $derived(auth.isAuthenticated ? authedLinks : guestLinks);
	const isDark = $derived(theme.current === 'dark');
</script>

<header class="header page">
	<Logo />

	<nav>
		{#each links as link (link.href)}
			<a href={link.href} class="link" class:active={page.url.pathname === link.href}>
				{link.label}
			</a>
		{/each}

		{#if auth.user?.is_staff}
			<a href="{API_URL}/admin/" class="link" target="_blank" rel="noopener">адмінка</a>
		{/if}

		{#if auth.isAuthenticated}
			<button type="button" class="link" onclick={() => auth.logout()}>вихід</button>
		{:else}
			<a href="/login" class="link" class:active={page.url.pathname === '/login'}>вхід</a>
		{/if}

		<button
			type="button"
			class="toggle"
			onclick={() => theme.toggle()}
			aria-label={isDark ? 'світла тема' : 'темна тема'}
			title={isDark ? 'світла тема' : 'темна тема'}
		>
			{#if isDark}
				<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
					<circle cx="12" cy="12" r="4.5" />
					<path
						d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M19.1 4.9l-1.8 1.8M6.7 17.3l-1.8 1.8"
						stroke-linecap="round"
					/>
				</svg>
			{:else}
				<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
					<path d="M20 14.5A8.5 8.5 0 019.5 4a8.5 8.5 0 1010.5 10.5z" />
				</svg>
			{/if}
		</button>
	</nav>
</header>

<style>
	.header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 28px;
		padding-top: 20px;
		padding-bottom: 20px;
		flex-wrap: wrap;
	}

	nav {
		display: flex;
		align-items: center;
		gap: 6px;
		flex-wrap: wrap;
	}

	.link {
		background: none;
		border: var(--bw-thin) solid transparent;
		border-radius: 999px;
		padding: 6px 13px;
		font-size: 15px;
		font-weight: 600;
		cursor: pointer;
		transition:
			transform 0.08s ease,
			box-shadow 0.08s ease,
			border-color 0.08s ease;
	}

	.link:hover {
		border-color: var(--edge);
		transform: translate(-1px, -1px);
		box-shadow: var(--shadow-sm);
	}

	/* the boxed pill marks the current section, as in the mockup */
	.link.active {
		border-color: var(--edge);
		background: var(--lime);
		color: var(--on-lime);
		font-weight: 700;
		box-shadow: var(--shadow-sm);
	}

	.link.active:hover {
		transform: none;
		box-shadow: var(--shadow-sm);
	}

	.toggle {
		display: grid;
		place-items: center;
		width: 34px;
		height: 34px;
		margin-left: 6px;
		background: var(--surface);
		color: var(--ink);
		border: var(--border-thin);
		border-radius: 50%;
		box-shadow: var(--shadow-sm);
		cursor: pointer;
		transition:
			transform 0.08s ease,
			box-shadow 0.08s ease;
	}

	.toggle:hover {
		transform: translate(-1px, -1px);
		box-shadow: var(--shadow-md);
	}

	.toggle:active {
		transform: translate(3px, 3px);
		box-shadow: 0 0 0 var(--shadow-color);
	}

	@media (max-width: 900px) {
		.header {
			padding-top: 14px;
			padding-bottom: 14px;
			gap: 12px;
		}

		.link {
			font-size: 13px;
			padding: 5px 10px;
		}
	}
</style>
