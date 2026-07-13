<script lang="ts">
	import { goto } from '$app/navigation';
	import { API_URL } from '$lib/api/client';
	import { getCurrentUser, loginUser } from '$lib/api/user';
	import { auth } from '$lib/stores/auth.svelte';

	let email = $state('');
	let password = $state('');
	let loading = $state(false);
	let error = $state<string | null>(null);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		loading = true;
		error = null;

		try {
			const response = await loginUser({ email, password });

			// /login/ may return only tokens, so fetch the profile when the user is absent
			localStorage.setItem('access_token', response.access);
			const user = response.user ?? (await getCurrentUser());

			auth.setSession({ access: response.access, refresh: response.refresh }, user);
			await goto('/');
		} catch (e) {
			auth.clear();
			error = e instanceof Error ? e.message : 'Помилка входу. Перевірте email та пароль.';
		} finally {
			loading = false;
		}
	}

	function microsoftLogin() {
		window.location.href = `${API_URL}/auth/login/azuread-tenant-oauth2/`;
	}
</script>

<div class="wrap">
	<section class="card">
		<h1 class="section-title"><span class="mark">ВХІД</span></h1>

		<form onsubmit={submit}>
			<label>
				<span>email</span>
				<input class="field" type="email" bind:value={email} placeholder="your.email@ukma.edu.ua" required />
			</label>

			<label>
				<span>пароль</span>
				<input class="field" type="password" bind:value={password} placeholder="ваш пароль" required />
			</label>

			{#if error}
				<p class="error">{error}</p>
			{/if}

			<button type="submit" class="btn btn-ink" disabled={loading}>
				{loading ? 'вхід...' : 'увійти'}
			</button>
		</form>

		<div class="divider"><span>або</span></div>

		<button type="button" class="btn btn-outline full" onclick={microsoftLogin}>
			увійти через Microsoft
		</button>

		<p class="foot muted">
			немає акаунту? <a href="/register">зареєструватися</a>
		</p>
	</section>
</div>

<style>
	.wrap {
		display: grid;
		place-items: center;
		padding: 48px 0;
	}

	.card {
		width: 100%;
		max-width: 480px;
	}

	form {
		display: flex;
		flex-direction: column;
		gap: 18px;
		margin-top: 28px;
	}

	label {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	label span {
		font-size: 15px;
		font-weight: 600;
	}

	.btn {
		padding: 14px 22px;
	}

	.full {
		width: 100%;
	}

	.divider {
		display: flex;
		align-items: center;
		gap: 16px;
		margin: 22px 0;
		color: var(--ink-soft);
		font-size: 15px;
	}

	.divider::before,
	.divider::after {
		content: '';
		flex: 1;
		height: var(--bw-thin);
		background: var(--edge);
	}

	.error {
		margin: 0;
		padding: 10px 16px;
		background: var(--lime-soft);
		border-radius: var(--radius-sm);
		font-size: 15px;
	}

	.foot {
		margin: 24px 0 0;
		text-align: center;
		font-size: 15px;
	}

	.foot a {
		color: var(--blue);
		font-weight: 600;
	}

	.foot a:hover {
		text-decoration: underline;
		text-underline-offset: 3px;
	}
</style>
