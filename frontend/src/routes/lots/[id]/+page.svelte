<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { addCommentOrBid, deleteLot, getLotById } from '$lib/api/lots';
	import type { Lot, LotComment } from '$lib/api/types';
	import Comment from '$lib/components/Comment.svelte';
	import LotView from '$lib/components/LotView.svelte';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
	import ThemeScope from '$lib/components/ThemeScope.svelte';
	import { auth } from '$lib/stores/auth.svelte';

	const id = $derived(page.params.id ?? '');

	let lot = $state<Lot | null>(null);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let notice = $state<string | null>(null);

	let text = $state('');
	let amount = $state('');
	let replyTo = $state<LotComment | null>(null);
	let submitting = $state(false);
	let removing = $state(false);

	const roots = $derived((lot?.comments ?? []).filter((c) => c.parent === null));
	const minBid = $derived((lot?.last_bet ?? 0) + 10);

	$effect(() => {
		void load(id);
	});

	async function load(lotId: string) {
		loading = true;
		error = null;

		try {
			const data = await getLotById(lotId);

			// your own lot lives at /mylot, not here
			const userId = localStorage.getItem('user_id');
			if (userId && data.user === Number(userId)) {
				await goto('/mylot');
				return;
			}

			lot = data;
		} catch (e) {
			error = 'Помилка завантаження лоту';
			console.error(e);
		} finally {
			loading = false;
		}
	}

	function startReply(comment: LotComment) {
		replyTo = comment;
		amount = '';
		document.getElementById('bid-form')?.scrollIntoView({ behavior: 'smooth' });
	}

	async function removeLot() {
		if (!lot || !confirm(`Видалити лот #${lot.id} разом з усіма ставками й коментарями? Це не можна скасувати.`)) {
			return;
		}

		removing = true;

		try {
			await deleteLot(lot.id);
			await goto('/');
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Не вдалося видалити лот');
		} finally {
			removing = false;
		}
	}

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		notice = null;

		if (!text && !amount) {
			notice = 'Введіть коментар або ставку';
			return;
		}

		const body: Record<string, unknown> = {};

		if (amount && !replyTo) {
			const value = Number(amount);

			if (value < minBid) {
				notice = `Мінімальна ставка: ${minBid} грн`;
				return;
			}
			if (value > 10000) {
				notice = 'Максимальна ставка: 10000 грн';
				return;
			}

			body.amount = value;
		}

		if (text) body.text = text;
		if (replyTo) body.parent = replyTo.id;

		submitting = true;

		try {
			await addCommentOrBid(id, body);
			text = '';
			amount = '';
			replyTo = null;
			await load(id);
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка. Спробуйте ще раз.';
		} finally {
			submitting = false;
		}
	}
</script>

{#if loading}
	<p class="notice">завантаження...</p>
{:else if error}
	<p class="notice">{error}</p>
{:else if !lot}
	<p class="notice">лот не знайдено</p>
{:else}
	<ThemeScope theme={lot.theme} background={lot.background_image}>
		<section class="card title-card">
			<h1 class="section-title">
				<span class="mark">ЛОТ #{lot.lot_number ?? lot.id}</span>
				<span class="who">- {lot.first_name} {lot.last_name}</span>
			</h1>

			<div class="lot-actions">
				<a href="/complaints?lot={lot.id}" class="btn btn-outline">поскаржитись</a>
				{#if auth.user?.is_staff}
					<button type="button" class="btn btn-outline" disabled={removing} onclick={removeLot}>
						{removing ? 'видалення...' : 'видалити лот'}
					</button>
				{/if}
			</div>
		</section>

		{#if lot.auction_ended}
			<section class="card result">
				<h2 class="section-title"><span class="mark">АУКЦІОН ЗАВЕРШЕНО</span></h2>

				{#if lot.offline}
					<p>Цей лот розіграють на офлайн-аукціоні. Найвища ставка онлайн: <strong>{lot.last_bet} грн</strong>.</p>
				{:else if lot.payment}
					{#if lot.payment.is_paid}
						<p>Ви виграли цей лот. Оплату отримано, дякуємо!</p>
					{:else}
						<p>Вітаємо, ви виграли цей лот! До сплати: <strong>не менше {lot.payment.amount} грн</strong>. Більше можна, менше не зарахується.</p>
						<div class="important">
							<strong>Дуже важливо: напишіть у коментарі до платежу код</strong>
							<strong class="code">{lot.payment.code}</strong>
							<span>Без нього нам буде важко вас ідентифікувати, і оплату доведеться шукати вручну.</span>
						</div>
						{#if lot.payment.url}
							<a class="btn" href={lot.payment.url} target="_blank" rel="noopener noreferrer">оплатити на банку</a>
						{:else}
							<p class="muted">Посилання на оплату з'явиться тут згодом.</p>
						{/if}
						<p class="muted">Коли оплату буде підтверджено, це з'явиться тут. Якщо ви забули вказати код, <a href="/contacts">напишіть нам</a>.</p>
					{/if}
				{:else}
					<p>{lot.winner_name ? `Переможець: ${lot.winner_name}, ${lot.last_bet} грн` : 'Ставок на цей лот не було.'}</p>
				{/if}
			</section>

			<OfflineNotice />
		{/if}

		<section class="card">
			<LotView {lot} />
		</section>

		<section class="card">
			<h2 class="section-title"><span class="mark">СТАВКИ</span></h2>

			<div class="comments">
				{#each roots as comment (comment.id)}
					<Comment {comment} all={lot.comments ?? []} onreply={startReply} ondeleted={() => load(id)} />
				{:else}
					<p class="muted empty">ще немає ставок і коментарів</p>
				{/each}
			</div>

			<form id="bid-form" onsubmit={submit}>
				<h3 class="form-title">
					{replyTo
						? 'Відповісти на коментар'
						: lot.auction_ended
							? 'Залишити коментар'
							: 'Залишити коментар або зробити ставку'}
				</h3>

				{#if replyTo}
					<p class="replying">
						відповідь для <strong>{replyTo.user_name ?? 'Користувач'}</strong>
						<button type="button" class="cancel" onclick={() => (replyTo = null)}>скасувати</button>
					</p>
				{:else if !lot.auction_ended}
					<input
						class="field"
						type="number"
						bind:value={amount}
						min={minBid}
						max="10000"
						placeholder="ставка від {minBid} грн (необов'язково)"
					/>
				{/if}

				<textarea
					class="field area"
					bind:value={text}
					rows="4"
					placeholder={replyTo
						? 'ваша відповідь'
						: lot.auction_ended
							? 'ваш коментар'
							: "ваш коментар (необов'язково, якщо є ставка)"}
				></textarea>

				{#if notice}
					<p class="notice-inline">{notice}</p>
				{/if}

				<button type="submit" class="btn" disabled={submitting}>
					{submitting ? 'надсилання...' : replyTo ? 'відповісти' : 'надіслати'}
				</button>
			</form>
		</section>
	</ThemeScope>
{/if}

<style>
	.title-card {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 24px;
	}

	.title-card .section-title {
		text-transform: none;
	}

	.result p {
		margin: 14px 0 0;
	}

	.result .btn {
		margin-top: 16px;
	}

	.important {
		display: grid;
		justify-items: start;
		gap: 10px;
		margin-top: 16px;
		padding: 16px;
		border: var(--border);
		border-radius: var(--radius);
		background: var(--sunken);
	}

	.code {
		padding: 6px 14px;
		border: var(--border);
		border-radius: 6px;
		background: var(--surface);
		font-size: 24px;
		user-select: all;
	}

	.lot-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 12px;
	}

	.who {
		font-weight: 700;
		font-size: 30px;
	}

	.comments {
		margin: 26px 0 8px;
	}

	.empty {
		padding: 12px 0 20px;
	}

	form {
		display: flex;
		flex-direction: column;
		gap: 14px;
		align-items: flex-start;
		padding-top: 26px;
		border-top: var(--border-thin);
	}

	.form-title {
		margin: 0;
		font-size: 19px;
		font-weight: 700;
	}

	.replying {
		display: flex;
		align-items: center;
		gap: 14px;
		margin: 0;
		font-size: 15px;
	}

	.cancel {
		background: none;
		border: none;
		padding: 0;
		color: var(--blue);
		cursor: pointer;
		text-decoration: underline;
	}

	.area {
		border-radius: var(--radius-sm);
		resize: vertical;
	}

	.field {
		width: 100%;
	}

	.notice-inline {
		margin: 0;
		padding: 10px 16px;
		background: var(--lime-soft);
		border-radius: var(--radius-sm);
		font-size: 15px;
	}

	@media (max-width: 900px) {
		.title-card {
			flex-direction: column;
			align-items: flex-start;
		}
	}
</style>
