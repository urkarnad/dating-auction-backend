<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { finishDiscord } from '$lib/api/discord';

	let busy = $state(true);
	let title = $state('');
	let message = $state('');

	onMount(async () => {
		const code = page.url.searchParams.get('code');
		const state = page.url.searchParams.get('state');

		if (!code || !state) {
			title = 'НЕ ПІДКЛЮЧЕНО';
			message = 'Ви скасували підключення Discord.';
			busy = false;
			return;
		}

		try {
			const { message_sent } = await finishDiscord(code, state);
			title = 'DISCORD ПІДКЛЮЧЕНО';
			message = message_sent
				? 'Бот щойно надіслав вам перше повідомлення.'
				: 'Але бот не зміг вам написати. Дозвольте в Discord особисті повідомлення від учасників сервера й підключіть ще раз.';
		} catch (e) {
			title = 'ПОМИЛКА';
			message = e instanceof Error ? e.message : 'Не вдалося підключити Discord.';
		} finally {
			busy = false;
		}
	});
</script>

<div class="wrap">
	{#if busy}
		<p class="notice">підключаємо Discord...</p>
	{:else}
		<section class="card">
			<h1 class="section-title"><span class="mark">{title}</span></h1>
			<p class="muted">{message}</p>
			<a href="/profile" class="btn">до профілю</a>
		</section>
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
