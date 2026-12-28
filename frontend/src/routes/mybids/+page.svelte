<script lang="ts">
	import { getMyBids } from '$lib/api/bids';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
	import Select from '$lib/components/Select.svelte';

	type MyBid = {
		id: number;
		lot: number;
		amount: number;
		created_at: string;
		is_overbid?: boolean;
		is_cancelled?: boolean;
		auction_ended?: boolean;
		is_offline?: boolean;
		is_paid?: boolean;
		lot_info?: {
			lot_number?: number;
			first_name: string;
			last_name: string;
			current_bet?: number;
		};
	};

	let bids = $state<MyBid[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let status = $state('');

	$effect(() => {
		void load(status);
	});

	async function load(filter: string) {
		loading = true;
		error = null;

		try {
			bids = (await getMyBids(filter || undefined)) as unknown as MyBid[];
		} catch (e) {
			error = 'Помилка завантаження ставок';
			console.error(e);
		} finally {
			loading = false;
		}
	}

	function statusOf(bid: MyBid) {
		if (bid.is_cancelled) return 'ставку скасовано';
		if (bid.is_offline) return 'лот розіграють офлайн';
		if (bid.is_overbid) return 'ставку перебито';
		if (!bid.auction_ended) return 'ставка лідирує';
		return bid.is_paid ? 'перемога, оплачено' : 'перемога, очікує оплати';
	}

	function formatDate(value: string) {
		return new Date(value).toLocaleString('uk-UA');
	}
</script>

<div class="stack">
	<OfflineNotice />

	<section class="card head">
		<h1 class="section-title"><span class="mark">МОЇ СТАВКИ</span></h1>

		<div class="status">
			<Select
				bind:value={status}
				placeholder="усі ставки"
				options={[
					{ value: 'active', label: 'активні' },
					{ value: 'overbid', label: 'перебиті' }
				]}
			/>
		</div>
	</section>

	{#if loading}
		<p class="notice">завантаження...</p>
	{:else if error}
		<p class="notice">{error}</p>
	{:else if bids.length === 0}
		<p class="notice">ви ще не робили ставок</p>
	{:else}
		<div class="list">
			{#each bids as bid (bid.id)}
				<article class="card bid" class:overbid={bid.is_overbid}>
					<div class="top">
						<a class="lot-link" href="/lots/{bid.lot}">
							Лот #{bid.lot_info?.lot_number ?? bid.lot}
						</a>

						<span class="badge" class:lost={bid.is_overbid}>
							{statusOf(bid)}
						</span>
					</div>

					{#if bid.lot_info}
						<h2 class="name">{bid.lot_info.first_name} {bid.lot_info.last_name}</h2>
					{/if}

					<dl class="facts">
						<div>
							<dt class="muted">ваша ставка</dt>
							<dd>{bid.amount} грн</dd>
						</div>

						{#if bid.lot_info?.current_bet !== undefined}
							<div>
								<dt class="muted">поточна ставка</dt>
								<dd>{bid.lot_info.current_bet} грн</dd>
							</div>
						{/if}

						<div>
							<dt class="muted">дата</dt>
							<dd>{formatDate(bid.created_at)}</dd>
						</div>
					</dl>
				</article>
			{/each}
		</div>
	{/if}
</div>

<style>
	.head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 24px;
	}

	.status {
		width: auto;
		min-width: 220px;
	}

	.list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
		gap: 28px;
	}

	.top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
	}

	.lot-link {
		font-weight: 700;
		color: var(--blue);
	}

	.lot-link:hover {
		text-decoration: underline;
		text-underline-offset: 3px;
	}

	.badge {
		padding: 4px 12px;
		border: var(--border-thin);
		border-radius: 999px;
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
		font-size: 12px;
		font-weight: 700;
		white-space: nowrap;
	}

	.badge.lost {
		background: var(--surface);
		color: var(--ink-soft);
	}

	.name {
		margin: 14px 0 16px;
		font-size: 19px;
		font-weight: 800;
	}

	.facts {
		display: flex;
		flex-wrap: wrap;
		gap: 24px;
		margin: 0;
	}

	.facts div {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	dt {
		font-size: 14px;
	}

	dd {
		margin: 0;
		font-weight: 600;
	}

	@media (max-width: 900px) {
		.head {
			flex-direction: column;
			align-items: stretch;
		}

		.status {
			width: 100%;
		}
	}
</style>
