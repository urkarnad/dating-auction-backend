<script lang="ts">
	import { photoUrl, type Lot } from '$lib/api/types';

	let { lot }: { lot: Lot } = $props();

	let index = $state(0);

	const photos = $derived(lot.photos ?? []);

	const soundcloudSrc = $derived(
		lot.soundcloud_url
			? `https://w.soundcloud.com/player/?url=${encodeURIComponent(lot.soundcloud_url)}&color=%23A0EB32&auto_play=false`
			: null
	);

	const facts = $derived(
		[
			{ label: 'факультет', value: lot.faculty },
			{ label: 'спеціальність', value: lot.major },
			{ label: 'курс', value: lot.year },
			{ label: 'роль', value: lot.role }
		].filter((f): f is { label: string; value: string | number } => f.value !== null && f.value !== undefined && f.value !== '')
	);

	function move(step: number) {
		if (photos.length === 0) return;
		index = (index + step + photos.length) % photos.length;
	}
</script>

<div class="detail">
	<div class="gallery">
		{#if photos.length > 0}
			<img src={photoUrl(photos[index])} alt="{lot.first_name} {lot.last_name}" />

			{#if photos.length > 1}
				<button class="nav prev" onclick={() => move(-1)} aria-label="попереднє фото">‹</button>
				<button class="nav next" onclick={() => move(1)} aria-label="наступне фото">›</button>
				<span class="counter">{index + 1} / {photos.length}</span>
			{/if}
		{:else}
			<span class="muted">фото відсутнє</span>
		{/if}
	</div>

	<div class="info">
		{#if facts.length > 0}
			<dl class="meta">
				{#each facts as fact (fact.label)}
					<div class="fact">
						<dt>{fact.label}</dt>
						<dd>{fact.value}</dd>
					</div>
				{/each}
			</dl>
		{/if}

		<div class="price">
			<span class="price-label">поточна ставка</span>
			<span class="price-value">{lot.last_bet ?? 0} <small>грн</small></span>
		</div>

		{#if soundcloudSrc}
			<iframe
				title="soundcloud"
				src={soundcloudSrc}
				width="100%"
				height="140"
				frameborder="no"
				scrolling="no"
				allow="autoplay"
			></iframe>
		{/if}

		{#if lot.description}
			<div class="description">
				<span class="desc-label">про мене</span>
				<p>{lot.description}</p>
			</div>
		{:else}
			<p class="muted no-desc">опис ще не додано</p>
		{/if}

		{#if lot.instagram_url || lot.facebook_url}
			<div class="socials">
				{#if lot.instagram_url}
					<a href={lot.instagram_url} target="_blank" rel="noopener noreferrer" aria-label="Instagram">
						<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8">
							<rect x="2.5" y="2.5" width="19" height="19" rx="5.5" />
							<circle cx="12" cy="12" r="4.5" />
							<circle cx="17.6" cy="6.4" r="1.1" fill="currentColor" stroke="none" />
						</svg>
					</a>
				{/if}

				{#if lot.facebook_url}
					<a href={lot.facebook_url} target="_blank" rel="noopener noreferrer" aria-label="Facebook">
						<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
							<path
								d="M24 12.07C24 5.44 18.63.07 12 .07S0 5.44 0 12.07c0 5.99 4.39 10.95 10.13 11.85v-8.38H7.08v-3.47h3.05V9.43c0-3.01 1.79-4.67 4.53-4.67 1.31 0 2.69.24 2.69.24v2.95h-1.51c-1.49 0-1.96.93-1.96 1.87v2.25h3.33l-.53 3.47h-2.8v8.38C19.61 23.02 24 18.06 24 12.07z"
							/>
						</svg>
					</a>
				{/if}
			</div>
		{/if}
	</div>
</div>

<style>
	.detail {
		display: grid;
		grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
		gap: 30px;
	}

	.gallery {
		position: relative;
		aspect-ratio: 1;
		border: var(--border-thin);
		border-radius: var(--radius-sm);
		background: var(--sunken);
		overflow: hidden;
		display: grid;
		place-items: center;
	}

	.gallery img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	.nav {
		position: absolute;
		top: 50%;
		transform: translateY(-50%);
		display: grid;
		place-items: center;
		width: 34px;
		height: 34px;
		border: var(--border-thin);
		border-radius: 50%;
		background: var(--surface);
		color: var(--ink);
		box-shadow: var(--shadow-sm);
		font-size: 20px;
		line-height: 1;
		cursor: pointer;
	}

	.nav:hover {
		box-shadow: var(--shadow-md);
	}

	.prev {
		left: 10px;
	}

	.next {
		right: 10px;
	}

	.counter {
		position: absolute;
		right: 10px;
		bottom: 10px;
		padding: 2px 10px;
		border: var(--border-thin);
		border-radius: 999px;
		background: var(--surface);
		color: var(--ink);
		font-size: 12px;
		font-weight: 700;
	}

	.info {
		display: flex;
		flex-direction: column;
		gap: 16px;
	}

	/* labelled cells: the label stays quiet, the value carries the size */
	.meta {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
		gap: 1px;
		margin: 0;
		border: var(--border-thin);
		border-radius: var(--radius);
		background: var(--edge);
		box-shadow: var(--shadow-sm);
		overflow: hidden;
	}

	/* the 1px grid gap shows the --edge behind, drawing hairline dividers between cells */
	.fact {
		display: flex;
		flex-direction: column;
		gap: 3px;
		padding: 12px 16px;
		background: var(--surface);
	}

	.fact dt {
		font-size: 10px;
		text-transform: uppercase;
		letter-spacing: 0.09em;
		font-weight: 800;
		color: var(--ink-soft);
	}

	.fact dd {
		margin: 0;
		font-size: 19px;
		font-weight: 800;
		line-height: 1.25;
	}

	/* the headline number of the whole page — it should read first */
	.price {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		padding: 12px 18px;
		border: var(--border);
		border-radius: var(--radius-sm);
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
	}

	.price-label {
		font-size: 16px;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-weight: 800;
	}

	.price-value {
		font-size: 30px;
		font-weight: 800;
		line-height: 1;
		white-space: nowrap;
	}

	.price-value small {
		font-size: 15px;
		font-weight: 700;
	}

	iframe {
		border: var(--border-thin);
		border-radius: var(--radius-sm);
		display: block;
	}

	/* a labelled panel: the tab names the content so the block never reads as filler */
	.description {
		position: relative;
		margin: 8px 0 0;
		padding: 22px 22px 20px;
		border: var(--border-thin);
		border-radius: var(--radius);
		background: var(--sunken);
	}

	.desc-label {
		position: absolute;
		top: -11px;
		left: 20px;
		padding: 2px 12px;
		border: var(--border-thin);
		border-radius: 999px;
		background: var(--surface);
		font-size: 11px;
		font-weight: 800;
		text-transform: uppercase;
		letter-spacing: 0.08em;
	}

	.description p {
		margin: 0;
		white-space: pre-wrap;
		font-size: 16px;
		line-height: 1.65;
	}

	.no-desc {
		margin: 0;
		padding: 18px 20px;
		border: 2px dashed var(--ink-soft);
		border-radius: var(--radius-sm);
		font-size: 14px;
	}

	.socials {
		display: flex;
		gap: 10px;
		margin-top: auto;
		padding-top: 8px;
	}

	.socials a {
		display: grid;
		place-items: center;
		width: 36px;
		height: 36px;
		border: var(--border-thin);
		border-radius: 50%;
		box-shadow: var(--shadow-sm);
	}

	.socials a:hover {
		box-shadow: var(--shadow-md);
		color: var(--blue);
	}

	@media (max-width: 900px) {
		.detail {
			grid-template-columns: 1fr;
			gap: 20px;
		}
	}
</style>
