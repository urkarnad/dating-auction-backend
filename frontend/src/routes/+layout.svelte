<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { theme } from '$lib/stores/theme.svelte';
	import Header from '$lib/components/Header.svelte';
	import Footer from '$lib/components/Footer.svelte';

	let { children } = $props();

	const PUBLIC = ['/login', '/register', '/rules', '/contacts', '/auth/callback'];

	const isPublic = $derived(PUBLIC.includes(page.url.pathname));

	onMount(() => {
		theme.init();
		auth.init();
	});

	$effect(() => {
		if (auth.loading) return;
		if (!auth.isAuthenticated && !isPublic) goto('/login');
		if (auth.isAuthenticated && (page.url.pathname === '/login' || page.url.pathname === '/register')) {
			goto('/');
		}
	});
</script>

<div class="shell">
	<Header />

	{#if auth.user?.is_banned}
		<div class="page">
			<div class="banned" role="alert">
				<strong>Вас забанено</strong>
				<p>
					Ви можете переглядати сайт, але не можете робити ставки, коментувати чи змінювати лот і профіль. Ваші
					ставки скасовано. Якщо це помилка, <a href="/contacts">напишіть нам</a>.
				</p>
			</div>
		</div>
	{/if}

	<main class="page content">
		{#if auth.loading}
			<p class="notice">завантаження...</p>
		{:else if !auth.isAuthenticated && !isPublic}
			<p class="notice">перенаправлення...</p>
		{:else}
			{@render children()}
		{/if}
	</main>

	<Footer />
</div>

<style>
	.shell {
		display: flex;
		flex-direction: column;
		min-height: 100vh;
	}

	.content {
		flex: 1;
	}

	.banned {
		margin-bottom: 20px;
		padding: 16px 22px;
		background: var(--pink);
		color: #fff;
		border: var(--border);
		border-radius: var(--radius-sm);
		box-shadow: var(--shadow-sm);
	}

	.banned strong {
		font-size: 20px;
		font-weight: 800;
		text-transform: uppercase;
	}

	.banned p {
		margin: 6px 0 0;
		font-weight: 600;
	}

	.banned a {
		text-decoration: underline;
		text-underline-offset: 3px;
	}
</style>
