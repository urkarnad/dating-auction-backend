<script lang="ts">
	import { IMAGE_ACCEPT } from '$lib/images';
	let {
		src,
		label = 'фото',
		round = false,
		busy = false,
		onpick,
		onremove
	}: {
		src: string | null;
		label?: string;
		round?: boolean;
		busy?: boolean;
		onpick: (file: File) => void;
		onremove: () => void;
	} = $props();

	let input: HTMLInputElement;

	function choose(event: Event) {
		const file = (event.target as HTMLInputElement).files?.[0];
		if (file) onpick(file);
		input.value = '';
	}
</script>

<div class="picker">
	<div class="preview" class:round>
		{#if src}
			<img {src} alt={label} />
		{:else}
			<span class="muted">немає фото</span>
		{/if}
	</div>

	<div class="actions">
		<button type="button" class="btn" disabled={busy} onclick={() => input.click()}>
			{busy ? 'завантаження...' : 'завантажити'}
		</button>

		{#if src}
			<button type="button" class="btn btn-outline" disabled={busy} onclick={onremove}>видалити</button>
		{/if}
	</div>

	<input bind:this={input} type="file" accept={IMAGE_ACCEPT} hidden onchange={choose} />
</div>

<style>
	.picker {
		display: flex;
		flex-direction: column;
		gap: 16px;
	}

	.preview {
		display: grid;
		place-items: center;
		aspect-ratio: 1;
		border: var(--border);
		border-radius: var(--radius-sm);
		background: var(--sunken);
		box-shadow: var(--shadow-sm);
		overflow: hidden;
	}

	.round {
		border-radius: 50%;
	}

	.preview img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	/* the column is narrower than both buttons together, so let them stack */
	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: 12px;
	}

	.actions .btn {
		flex: 1 1 auto;
	}
</style>
