<script lang="ts">
	import { IMAGE_ACCEPT } from '$lib/images';
	import type { BgFit, CardStyle, LotTheme, Pattern } from '$lib/api/types';

	let {
		theme = $bindable(),
		background,
		busy = false,
		onupload,
		onremove
	}: {
		theme: LotTheme;
		background: string | null;
		busy?: boolean;
		onupload: (file: File) => void;
		onremove: () => void;
	} = $props();

	let input = $state<HTMLInputElement>();

	const PATTERNS: { value: Pattern; label: string }[] = [
		{ value: 'none', label: 'без візерунка' },
		{ value: 'dots', label: 'крапки' },
		{ value: 'grid', label: 'сітка' },
		{ value: 'hearts', label: 'сердечка' }
	];

	const CARD_STYLES: { value: CardStyle; label: string }[] = [
		{ value: 'solid', label: 'звичайні' },
		{ value: 'glass', label: 'скляні' },
		{ value: 'outline', label: 'прозорі' }
	];

	const FITS: { value: BgFit; label: string }[] = [
		{ value: 'cover', label: 'на весь фон' },
		{ value: 'contain', label: 'вмістити' },
		{ value: 'tile', label: 'плиткою' }
	];

	const STICKERS = ['', '🌸', '💖', '🔥', '⭐', '🍓', '🦋', '🐈', '🎧', '👽'];

	function choose(event: Event) {
		const file = (event.target as HTMLInputElement).files?.[0];
		if (file) onupload(file);
		if (input) input.value = '';
	}

	function reset() {
		theme = {};
	}
</script>

<div class="editor">
	<div class="row">
		<label class="color">
			<span>фон</span>
			<input type="color" bind:value={theme.bg_color} />
		</label>

		<label class="color">
			<span>акцент</span>
			<input type="color" bind:value={theme.accent} />
		</label>

		<label class="color">
			<span>текст</span>
			<input type="color" bind:value={theme.text} />
		</label>
	</div>

	<div class="group">
		<span class="label">візерунок</span>
		<div class="chips">
			{#each PATTERNS as option (option.value)}
				<button
					type="button"
					class="chip"
					class:on={(theme.pattern ?? 'none') === option.value}
					onclick={() => (theme.pattern = option.value)}
				>
					{option.label}
				</button>
			{/each}
		</div>
	</div>

	<div class="group">
		<span class="label">картки</span>
		<div class="chips">
			{#each CARD_STYLES as option (option.value)}
				<button
					type="button"
					class="chip"
					class:on={(theme.card_style ?? 'solid') === option.value}
					onclick={() => (theme.card_style = option.value)}
				>
					{option.label}
				</button>
			{/each}
		</div>
	</div>

	<div class="group">
		<span class="label">стікер</span>
		<div class="chips">
			{#each STICKERS as sticker (sticker)}
				<button
					type="button"
					class="chip emoji"
					class:on={(theme.sticker ?? '') === sticker}
					onclick={() => (theme.sticker = sticker)}
				>
					{sticker || 'без'}
				</button>
			{/each}
		</div>
	</div>

	<div class="group">
		<span class="label">фонове зображення</span>

		<div class="bg-row">
			<div class="preview" class:empty={!background}>
				{#if background}
					<img src={background} alt="фон" />
				{:else}
					<span class="muted">немає</span>
				{/if}
			</div>

			<div class="bg-actions">
				<button type="button" class="btn" disabled={busy} onclick={() => input?.click()}>
					{busy ? 'завантаження...' : 'завантажити'}
				</button>

				{#if background}
					<button type="button" class="btn btn-outline" disabled={busy} onclick={onremove}>
						прибрати
					</button>
				{/if}
			</div>
		</div>

		{#if background}
			<div class="chips">
				{#each FITS as option (option.value)}
					<button
						type="button"
						class="chip"
						class:on={(theme.bg_fit ?? 'cover') === option.value}
						onclick={() => (theme.bg_fit = option.value)}
					>
						{option.label}
					</button>
				{/each}
			</div>

			<label class="dim">
				<span>затемнення фону: {theme.bg_dim ?? 0}%</span>
				<input type="range" min="0" max="80" step="5" bind:value={theme.bg_dim} />
			</label>
		{/if}
	</div>

	<input bind:this={input} type="file" accept={IMAGE_ACCEPT} hidden onchange={choose} />

	<button type="button" class="btn btn-outline" onclick={reset}>скинути тему</button>
</div>

<style>
	.editor {
		display: flex;
		flex-direction: column;
		gap: 18px;
		margin-top: 22px;
	}

	.row {
		display: flex;
		flex-wrap: wrap;
		gap: 16px;
	}

	.color {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 6px 14px 6px 16px;
		border: var(--border-thin);
		border-radius: 999px;
		box-shadow: var(--shadow-sm);
		font-weight: 700;
		font-size: 14px;
	}

	.color input {
		width: 38px;
		height: 30px;
		padding: 0;
		border: var(--border-thin);
		border-radius: 8px;
		background: none;
		cursor: pointer;
	}

	.group {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.label {
		font-size: 15px;
		font-weight: 600;
	}

	.chips {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.chip {
		padding: 7px 15px;
		border: var(--border-thin);
		border-radius: 999px;
		background: var(--surface);
		color: var(--ink);
		font-size: 13px;
		font-weight: 700;
		cursor: pointer;
		transition:
			transform 0.08s ease,
			box-shadow 0.08s ease;
	}

	.chip:hover {
		box-shadow: var(--shadow-sm);
	}

	.chip.on {
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
	}

	.emoji {
		font-size: 17px;
		min-width: 44px;
	}

	.bg-row {
		display: flex;
		align-items: center;
		gap: 14px;
	}

	.preview {
		width: 110px;
		height: 70px;
		display: grid;
		place-items: center;
		border: var(--border-thin);
		border-radius: var(--radius-sm);
		background: var(--sunken);
		overflow: hidden;
		flex: none;
	}

	.preview img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	.bg-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
	}

	.dim {
		display: flex;
		flex-direction: column;
		gap: 6px;
		font-size: 13px;
		font-weight: 600;
		max-width: 320px;
	}

	.dim input {
		accent-color: var(--pink);
	}
</style>
