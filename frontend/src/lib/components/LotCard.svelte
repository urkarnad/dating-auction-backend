<script lang="ts">
	import type { Lot } from '$lib/api/types';

	let { lot }: { lot: Lot } = $props();

	const name = $derived(`${lot.first_name} ${lot.last_name}`.trim());
</script>

<article class="lot">
	<a href="/lots/{lot.id}" class="photo">
		{#if lot.main_photo}
			<img src={lot.main_photo} alt={name} loading="lazy" />
		{:else}
			<span class="empty muted">немає фото</span>
		{/if}

		<span class="tag">#{lot.lot_number ?? lot.id}</span>
	</a>

	<h3 class="name">{name}</h3>

	{#if lot.description}
		<p class="description">{lot.description}</p>
	{/if}

	<div class="foot">
		<span class="bet">
			<span class="muted">ставка</span>
			<strong>{lot.last_bet ?? 0} грн</strong>
		</span>

		<a href="/lots/{lot.id}" class="btn">зробити ставку</a>
	</div>
</article>

<style>
	.lot {
		display: flex;
		flex-direction: column;
		background: var(--surface);
		border: var(--border);
		border-radius: var(--radius);
		box-shadow: var(--shadow);
		padding: 14px;
		transition:
			transform 0.12s ease,
			box-shadow 0.12s ease;
	}

	/* lift and tilt a hair on hover — the sticker feel */
	.lot:hover {
		transform: translate(-3px, -3px) rotate(-0.5deg);
		box-shadow: var(--shadow-lift);
	}

	.photo {
		position: relative;
		display: block;
		aspect-ratio: 1;
		border: var(--border-thin);
		border-radius: var(--radius-sm);
		overflow: hidden;
		background: var(--sunken);
	}

	.photo img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		display: block;
	}

	.empty {
		display: grid;
		place-items: center;
		width: 100%;
		height: 100%;
		font-size: 13px;
	}

	/* lot number sticker, pinned to the photo corner */
	.tag {
		position: absolute;
		top: 8px;
		left: 8px;
		padding: 2px 9px;
		border: var(--border-thin);
		border-radius: 999px;
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
		font-size: 12px;
		font-weight: 800;
	}

	.name {
		margin: 14px 0 6px;
		font-size: 18px;
		font-weight: 800;
		line-height: 1.2;
	}

	.description {
		margin: 0;
		color: var(--ink-soft);
		font-size: 14px;
		/* two lines, then ellipsis — keeps every card the same height */
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.foot {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin-top: auto;
		padding-top: 16px;
	}

	.bet {
		display: flex;
		flex-direction: column;
		line-height: 1.2;
		white-space: nowrap;
	}

	.bet .muted {
		font-size: 11px;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-weight: 700;
	}

	.bet strong {
		font-size: 15px;
	}

	.btn {
		font-size: 13px;
		padding: 8px 15px;
	}
</style>
