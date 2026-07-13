<script lang="ts">
	import { goto } from '$app/navigation';
	import { getCurrentUser, registerUser } from '$lib/api/user';
	import { auth } from '$lib/stores/auth.svelte';

	let email = $state('');
	let firstName = $state('');
	let lastName = $state('');
	let password = $state('');
	let confirmPassword = $state('');
	let loading = $state(false);
	let error = $state<string | null>(null);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		error = null;

		if (password !== confirmPassword) {
			error = 'Паролі не збігаються!';
			return;
		}

		if (!email.endsWith('@ukma.edu.ua')) {
			error = 'Реєстрація можлива лише через корпоративну пошту НаУКМА (@ukma.edu.ua)';
			return;
		}

		loading = true;

		try {
			const response = await registerUser({
				email,
				first_name: firstName,
				last_name: lastName,
				password,
				confirm_password: confirmPassword
			});

			localStorage.setItem('access_token', response.access);
			const user = response.user ?? (await getCurrentUser());

			auth.setSession({ access: response.access, refresh: response.refresh }, user);
			await goto('/');
		} catch (e) {
			auth.clear();
			error = e instanceof Error ? e.message : 'Помилка реєстрації. Спробуйте ще раз.';
		} finally {
			loading = false;
		}
	}
</script>

<div class="wrap">
	<section class="card">
		<h1 class="section-title"><span class="mark">РЕЄСТРАЦІЯ</span></h1>

		<form onsubmit={submit}>
			<label>
				<span>email</span>
				<input class="field" type="email" bind:value={email} placeholder="your.email@ukma.edu.ua" required />
			</label>

			<div class="two">
				<label>
					<span>ім'я</span>
					<input class="field" type="text" bind:value={firstName} required />
				</label>

				<label>
					<span>прізвище</span>
					<input class="field" type="text" bind:value={lastName} required />
				</label>
			</div>

			<label>
				<span>пароль</span>
				<input class="field" type="password" bind:value={password} required />
			</label>

			<label>
				<span>підтвердіть пароль</span>
				<input class="field" type="password" bind:value={confirmPassword} required />
			</label>

			{#if error}
				<p class="error">{error}</p>
			{/if}

			<button type="submit" class="btn btn-ink" disabled={loading}>
				{loading ? 'реєстрація...' : 'зареєструватися'}
			</button>
		</form>

		<p class="foot muted">вже маєте акаунт? <a href="/login">увійти</a></p>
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
		max-width: 560px;
	}

	form {
		display: flex;
		flex-direction: column;
		gap: 18px;
		margin-top: 28px;
	}

	.two {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 18px;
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

	@media (max-width: 600px) {
		.two {
			grid-template-columns: 1fr;
		}
	}
</style>
