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
</style>
