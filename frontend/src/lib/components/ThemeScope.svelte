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

	/* the logo's pixel heart as a mask, so it takes the lot's own text colour like the other patterns */
	.pattern-hearts::before {
		--heart: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='30' height='30' shape-rendering='crispEdges'%3E%3Cpath d='M11 10h2v1h-2zM16 10h2v1h-2zM10 11h4v1h-4zM15 11h4v1h-4zM9 12h11v3h-11zM10 15h9v1h-9zM11 16h7v1h-7zM12 17h5v1h-5zM13 18h3v1h-3zM14 19h1v1h-1z'/%3E%3C/svg%3E");
		content: '';
		position: absolute;
		inset: 0;
		background: currentColor;
		-webkit-mask: var(--heart) 0 0 / 30px 30px;
		mask: var(--heart) 0 0 / 30px 30px;
		pointer-events: none;
	}

	.pattern-dots,
	.pattern-grid {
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
