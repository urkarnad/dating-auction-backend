<script lang="ts">
	import { page } from '$app/state';
	import { getComplaintThemes, getComplaintsList, submitComplaint } from '$lib/api/complaints';
	import type { Complaint, ComplaintTheme } from '$lib/api/types';
	import Select from '$lib/components/Select.svelte';

	let complaints = $state<Complaint[]>([]);
	let themes = $state<ComplaintTheme[]>([]);
	let loading = $state(true);
	let sending = $state(false);
	let notice = $state<string | null>(null);

	// set by the "поскаржитись" button on a lot
	const lotId = $derived(Number(page.url.searchParams.get('lot')) || null);

	let theme = $state('');
	let text = $state('');

	$effect(() => {
		void load();
	});

	async function load() {
		loading = true;

		// one failing must not take the other down with it
		const [list, options] = await Promise.allSettled([getComplaintsList(), getComplaintThemes()]);

		if (list.status === 'fulfilled') complaints = list.value;
		if (options.status === 'fulfilled') themes = options.value;
		else notice = 'Не вдалося завантажити теми скарг. Оновіть сторінку.';

		loading = false;
	}

	async function send(event: SubmitEvent) {
		event.preventDefault();
		notice = null;

		if (!theme) {
			notice = 'Оберіть тему скарги';
			return;
		}

		sending = true;

		try {
			await submitComplaint(Number(theme), { text, lot: lotId });
			text = '';
			theme = '';
			notice = 'Скаргу надіслано';
			await load();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка надсилання скарги';
		} finally {
			sending = false;
		}
	}

	function themeName(value: Complaint['theme']) {
		if (!value) return 'без теми';
		return typeof value === 'string' ? value : value.name;
	}
</script>

<div class="stack">
	<section class="card">
		<h1 class="section-title"><span class="mark">СКАРГА</span></h1>

		{#if lotId}
			<p class="about">на <a href="/lots/{lotId}">лот #{lotId}</a></p>
		{:else}
			<p class="about muted">Щоб поскаржитися на конкретний лот, натисніть «поскаржитись» на його сторінці.</p>
		{/if}

		<form onsubmit={send}>
			<div class="pick">
				<span>тема</span>
				<Select
					bind:value={theme}
					placeholder="оберіть тему"
					options={themes.map((t) => ({ value: String(t.id), label: t.name }))}
				/>
			</div>

			<label>
				<span>опис</span>
				<textarea class="field area" rows="5" bind:value={text} placeholder="опишіть проблему..." required
				></textarea>
			</label>

			{#if notice}
				<p class="msg">{notice}</p>
			{/if}

			<button type="submit" class="btn btn-ink" disabled={sending}>
				{sending ? 'надсилання...' : 'надіслати скаргу'}
			</button>
		</form>
	</section>

	<section class="card">
		<h2 class="section-title"><span class="mark">МОЇ СКАРГИ</span></h2>

		{#if loading}
			<p class="notice">завантаження...</p>
		{:else if complaints.length === 0}
			<p class="muted empty">скарг ще немає</p>
		{:else}
			<ul class="list">
				{#each complaints as complaint (complaint.id)}
					<li>
						<a href="/complaints/{complaint.id}">
							<span class="top">
								<span class="theme">{themeName(complaint.theme)}</span>
								<span class="date muted">{new Date(complaint.created_at).toLocaleDateString('uk-UA')}</span>
							</span>

							{#if complaint.lot}
								<span class="date muted">лот #{complaint.lot} {complaint.lot_name}</span>
							{/if}

							<span class="preview muted">{complaint.text}</span>
						</a>
					</li>
				{/each}
			</ul>
		{/if}
	</section>
</div>

<style>
	form {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 18px;
		margin-top: 26px;
		max-width: 640px;
	}

	.about {
		margin: 16px 0 0;
		font-size: 15px;
	}

	.about a {
		color: var(--blue);
		font-weight: 600;
	}

	label,
	.pick {
		display: flex;
		flex-direction: column;
		gap: 8px;
		width: 100%;
	}

	label span,
	.pick span {
		font-size: 15px;
		font-weight: 600;
	}

	.area {
		border-radius: var(--radius-sm);
		resize: vertical;
	}

	.msg {
		margin: 0;
		padding: 10px 16px;
		background: var(--lime-soft);
		border-radius: var(--radius-sm);
		font-size: 15px;
	}

	.btn {
		padding: 13px 30px;
	}

	.list {
		list-style: none;
		margin: 22px 0 0;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
		gap: 14px;
	}

	/* each complaint is its own bordered tile, same language as the lot cards */
	li a {
		display: flex;
		flex-direction: column;
		gap: 8px;
		height: 100%;
		padding: 18px 22px;
		background: var(--surface);
		border: var(--border-thin);
		border-radius: 22px;
		box-shadow: var(--shadow-sm);
		transition:
			transform 0.1s ease,
			box-shadow 0.1s ease;
	}

	li a:hover {
		transform: translate(-2px, -2px);
		box-shadow: var(--shadow-md);
	}

	.top {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 12px;
	}

	.theme {
		font-weight: 800;
		font-size: 14px;
	}

	.preview {
		font-size: 13px;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.date {
		font-size: 12px;
		white-space: nowrap;
	}

	.empty {
		padding-top: 16px;
	}
</style>
