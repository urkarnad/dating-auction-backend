<script lang="ts">
	export type Option = { value: string; label: string };

	let {
		value = $bindable(''),
		options,
		placeholder = 'оберіть...',
		disabled = false,
		onchange
	}: {
		value?: string;
		options: Option[];
		placeholder?: string;
		disabled?: boolean;
		onchange?: () => void;
	} = $props();

	let open = $state(false);
	let root = $state<HTMLDivElement>();

	const selected = $derived(options.find((o) => o.value === value));
	const label = $derived(selected?.label ?? placeholder);

	function pick(option: Option) {
		value = option.value;
		open = false;
		onchange?.();
	}

	function toggle() {
		if (!disabled) open = !open;
	}

	// close when the click lands anywhere outside this component
	function onWindowClick(event: MouseEvent) {
		if (open && root && !root.contains(event.target as Node)) open = false;
	}

	function onKey(event: KeyboardEvent) {
		if (event.key === 'Escape') open = false;
	}
</script>

<svelte:window onclick={onWindowClick} onkeydown={onKey} />

<div class="select" bind:this={root}>
	<button
		type="button"
		class="trigger"
		class:placeholder={!selected}
		class:open
		{disabled}
		aria-haspopup="listbox"
		aria-expanded={open}
		onclick={toggle}
	>
		<span class="label">{label}</span>
		<span class="caret" aria-hidden="true"></span>
	</button>

	{#if open}
		<ul class="panel" role="listbox">
			{#if placeholder}
				<li>
					<button
						type="button"
						class="option"
						class:active={value === ''}
						role="option"
						aria-selected={value === ''}
						onclick={() => pick({ value: '', label: placeholder })}
					>
						{placeholder}
					</button>
				</li>
			{/if}

			{#each options as option (option.value)}
				<li>
					<button
						type="button"
						class="option"
						class:active={option.value === value}
						role="option"
						aria-selected={option.value === value}
						onclick={() => pick(option)}
					>
						{option.label}
					</button>
				</li>
			{/each}
		</ul>
	{/if}
</div>

<style>
	.select {
		position: relative;
		width: 100%;
	}

	.trigger {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		width: 100%;
		padding: 10px 18px;
		background: var(--surface);
		color: var(--ink);
		border: var(--border-thin);
		border-radius: 999px;
		cursor: pointer;
		text-align: left;
		transition:
			box-shadow 0.1s ease,
			transform 0.1s ease;
	}

	.trigger:hover:not(:disabled),
	.trigger.open {
		box-shadow: var(--shadow-sm);
	}

	.trigger:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.trigger.placeholder .label {
		color: var(--ink-soft);
	}

	.label {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.caret {
		flex: none;
		width: 11px;
		height: 7px;
		background: currentColor;
		clip-path: polygon(0 0, 100% 0, 50% 100%);
		transition: transform 0.12s ease;
	}

	.trigger.open .caret {
		transform: rotate(180deg);
	}

	/* the rounded panel a native <select> can never give us */
	.panel {
		position: absolute;
		z-index: 30;
		top: calc(100% + 8px);
		left: 0;
		right: 0;
		max-height: 260px;
		overflow-y: auto;
		list-style: none;
		margin: 0;
		padding: 6px;
		background: var(--surface);
		border: var(--border);
		border-radius: var(--radius);
		box-shadow: var(--shadow);
	}

	.option {
		display: block;
		width: 100%;
		padding: 9px 14px;
		background: none;
		border: none;
		border-radius: 999px;
		color: var(--ink);
		text-align: left;
		cursor: pointer;
	}

	.option:hover {
		background: var(--sunken);
	}

	.option.active {
		background: var(--lime);
		color: var(--on-lime);
		font-weight: 700;
	}
</style>
