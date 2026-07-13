<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { getCurrentUser } from '$lib/api/user';
	import { auth } from '$lib/stores/auth.svelte';

	let error = $state<string | null>(null);

	onMount(async () => {
		const params = page.url.searchParams;
		const access = params.get('access_token');
		const refresh = params.get('refresh_token');
		const oauthError = params.get('error');

		if (oauthError) {
			error = `Помилка авторизації: ${oauthError}`;
			return;
		}

		if (!access) {
			error = 'Токен не отримано. Спробуйте ще раз.';
			return;
		}

		try {
			// the profile request needs the token in place before it fires
			localStorage.setItem('access_token', access);
			if (refresh) localStorage.setItem('refresh_token', refresh);

			const user = await getCurrentUser();
			auth.setSession({ access, refresh }, user);
			await goto('/');
		} catch (e) {
			auth.clear();
			error = 'Не вдалося завантажити профіль користувача.';
			console.error(e);
		}
	});
</script>

<div class="wrap">
	{#if error}
		<section class="card">
			<h1 class="section-title"><span class="mark">ПОМИЛКА</span></h1>
			<p class="muted">{error}</p>
			<a href="/login" class="btn">повернутись до входу</a>
		</section>
	{:else}
		<p class="notice">авторизація... будь ласка, зачекайте</p>
	{/if}
</div>

<style>
	.wrap {
		display: grid;
		place-items: center;
		padding: 48px 0;
	}

	.card {
		max-width: 480px;
		text-align: center;
	}

	.card p {
		margin: 20px 0 24px;
	}

	.btn {
		display: inline-block;
	}
</style>
