<script lang="ts">
	import { page } from '$app/state';
	import { getComplaintsList } from '$lib/api/complaints';
	import type { Complaint } from '$lib/api/types';

	const id = $derived(Number(page.params.id));

	let complaint = $state<Complaint | null>(null);
	let loading = $state(true);

	$effect(() => {
		void load(id);
	});

	// the API exposes the list only, so the detail view picks its item out of it
	async function load(complaintId: number) {
		loading = true;

		try {
			const all = await getComplaintsList();
			complaint = all.find((item) => item.id === complaintId) ?? null;
		} catch (e) {
			console.error('Помилка завантаження скарги:', e);
		} finally {
			loading = false;
		}
	}

	function themeName(value: Complaint['theme']) {
		if (!value) return 'без теми';
		return typeof value === 'string' ? value : value.name;
	}
</script>

{#if loading}
	<p class="notice">завантаження...</p>
{:else if !complaint}
	<p class="notice">скаргу не знайдено</p>
{:else}
	<section class="card">
		<h1 class="section-title">
			<span class="mark">СКАРГА #{complaint.id}</span>
		</h1>

		<dl class="meta">
			<div>
				<dt class="muted">тема</dt>
				<dd>{themeName(complaint.theme)}</dd>
			</div>

			{#if complaint.lot}
				<div>
					<dt class="muted">лот</dt>
					<dd><a href="/lots/{complaint.lot}">#{complaint.lot} {complaint.lot_name}</a></dd>
				</div>
			{/if}

			<div>
				<dt class="muted">дата</dt>
				<dd>{new Date(complaint.created_at).toLocaleString('uk-UA')}</dd>
			</div>

			{#if complaint.status}
				<div>
					<dt class="muted">статус</dt>
					<dd>{complaint.status}</dd>
				</div>
			{/if}
		</dl>

		<p class="text">{complaint.text}</p>

		<a href="/complaints" class="btn btn-outline">до списку скарг</a>
	</section>
{/if}

<style>
	.meta {
		display: flex;
		flex-wrap: wrap;
		gap: 32px;
		margin: 26px 0;
	}

	.meta div {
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

	.text {
		margin: 0 0 28px;
		padding: 22px 24px;
		background: var(--bg);
		border-radius: var(--radius-sm);
		white-space: pre-wrap;
	}

	.btn {
		display: inline-block;
	}
</style>
