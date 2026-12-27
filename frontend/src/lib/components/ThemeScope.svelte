<script lang="ts">
	import type { LotTheme } from '$lib/api/types';

	let {
		theme,
		background,
		children
	}: {
		theme: LotTheme | null | undefined;
		background: string | null | undefined;
		children: import('svelte').Snippet;
	} = $props();

	const t = $derived(theme ?? {});

	// Only values the server validated ever reach here (hex colours and fixed
	// choices), so they are safe to interpolate into a style attribute.
	const vars = $derived(
		[
			t.bg_color ? `--bg:${t.bg_color}` : '',
			t.text ? `--ink:${t.text}` : '',
			t.accent ? `--lime:${t.accent}` : '',
			t.accent ? `--pink:${t.accent}` : '',
			`--bg-dim:${(t.bg_dim ?? 0) / 100}`,
			background ? `--bg-image:url("${background}")` : ''
		]
			.filter(Boolean)
			.join(';')
	);

	const fit = $derived(t.bg_fit ?? 'cover');
	const pattern = $derived(t.pattern ?? 'none');
	const cardStyle = $derived(t.card_style ?? 'solid');
</script>

<div
	class="scope pattern-{pattern} card-{cardStyle} fit-{fit}"
	class:has-image={!!background}
	style={vars}
>
	{#if background}
		<div class="backdrop" aria-hidden="true"></div>
	{/if}

	{#if t.sticker}
		<span class="sticker" aria-hidden="true">{t.sticker}</span>
	{/if}

	<div class="content">
		{@render children()}
	</div>
</div>

<style>
	.scope {
		position: relative;
		margin: 0 -20px;
		padding: 20px;
		border-radius: var(--radius);
		background-color: var(--bg);
		color: var(--ink);
		overflow: hidden;
	}

	.backdrop {
		position: absolute;
		inset: 0;
		background-image: var(--bg-image);
		background-position: center;
		z-index: 0;
	}

	.fit-cover .backdrop {
		background-size: cover;
		background-repeat: no-repeat;
	}

	.fit-contain .backdrop {
		background-size: contain;
		background-repeat: no-repeat;
	}

	.fit-tile .backdrop {
		background-size: 220px;
		background-repeat: repeat;
	}

	/* dim veil sits over the photo so the cards keep their contrast */
	.backdrop::after {
		content: '';
		position: absolute;
		inset: 0;
		background: var(--bg);
		opacity: var(--bg-dim);
	}

	.content {
		position: relative;
		z-index: 1;
		display: flex;
		flex-direction: column;
		gap: var(--gap);
	}

	/* ---- patterns ---- */

	.pattern-dots {
		background-image: radial-gradient(currentColor 1.5px, transparent 1.5px);
		background-size: 20px 20px;
	}

	.pattern-grid {
		background-image:
			linear-gradient(currentColor 1px, transparent 1px),
			linear-gradient(90deg, currentColor 1px, transparent 1px);
		background-size: 28px 28px;
	}

	.pattern-hearts {
		background-image: radial-gradient(circle at 50% 60%, currentColor 3px, transparent 3.5px);
		background-size: 26px 26px;
	}

	.pattern-dots,
	.pattern-grid,
	.pattern-hearts {
		background-blend-mode: normal;
	}

	.sticker {
		position: absolute;
		top: 10px;
		right: 16px;
		z-index: 2;
		font-size: 46px;
		line-height: 1;
		transform: rotate(12deg);
		pointer-events: none;
	}

	/* ---- card styles: restyle the cards this lot page renders ---- */

	.card-glass .content :global(.card) {
		background: color-mix(in srgb, var(--surface) 55%, transparent);
		backdrop-filter: blur(10px);
	}

	.card-outline .content :global(.card) {
		background: transparent;
		box-shadow: none;
	}

	@media (max-width: 900px) {
		.scope {
			margin: 0 -8px;
			padding: 10px;
		}

		.sticker {
			font-size: 32px;
		}
	}
</style>
