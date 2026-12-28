<script lang="ts">
	import { getLots } from '$lib/api/lots';
	import { getFaculties, getGenders, getRoles, getYears } from '$lib/api/filters';
	import type { Gender, Lot, Named, Year } from '$lib/api/types';
	import LotCard from '$lib/components/LotCard.svelte';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
	import Select from '$lib/components/Select.svelte';

	const SORTS = [
		{ value: 'price_asc', label: 'ціна ↑' },
		{ value: 'price_desc', label: 'ціна ↓' },
		{ value: 'created_at_asc', label: 'старі' },
		{ value: 'created_at_desc', label: 'нові' }
	];

	const PHOTO_OPTIONS = [{ value: 'true', label: 'тільки з фото' }];

	let lots = $state<Lot[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);

	let faculties = $state<Named[]>([]);
	let roles = $state<Named[]>([]);
	let years = $state<Year[]>([]);
	let genders = $state<Gender[]>([]);

	let sort = $state('');
	let gender = $state('');
	let hasPhoto = $state('');
	let role = $state('');
	let faculty = $state('');
	let year = $state('');

	// `search` is what the user types; `query` is what has actually been submitted
	let search = $state('');
	let query = $state('');

	let currentPage = $state(1);
	let totalCount = $state(0);
	let totalPages = $state(1);

	$effect(() => {
		void loadFilters();
	});

	// re-runs whenever any filter or the submitted query changes
	$effect(() => {
		void loadLots({ page: currentPage, sort, gender, has_photo: hasPhoto, role, faculty, year, search: query });
	});

	async function loadFilters() {
		try {
			[faculties, roles, years, genders] = await Promise.all([
				getFaculties(),
				getRoles(),
				getYears(),
				getGenders()
			]);
		} catch (e) {
			console.error('Помилка завантаження фільтрів:', e);
		}
	}

	async function loadLots(params: Record<string, string | number>) {
		loading = true;
		error = null;

		try {
			const data = await getLots(params);

			if (Array.isArray(data)) {
				lots = data;
				totalCount = data.length;
				totalPages = 1;
			} else {
				lots = data.results;
				totalCount = data.count;
				totalPages = Math.max(1, Math.ceil(data.count / (data.page_size || 10)));
			}
		} catch (e) {
			error = 'Помилка завантаження лотів';
			console.error(e);
		} finally {
			loading = false;
		}
	}

	function submitSearch(event: SubmitEvent) {
		event.preventDefault();
		currentPage = 1;
		query = search;
	}

	function changePage(next: number) {
		if (next < 1 || next > totalPages) return;
		currentPage = next;
		window.scrollTo({ top: 0, behavior: 'smooth' });
	}

	// any filter change sends you back to page one
	function resetPage() {
		currentPage = 1;
	}
</script>

<div class="stack">
	<OfflineNotice />

	<section class="card filters">
		<h2 class="section-title"><span class="mark">ФІЛЬТРИ:</span></h2>

		<div class="grid">
			<Select bind:value={sort} placeholder="сортування" onchange={resetPage} options={SORTS} />

			<Select
				bind:value={gender}
				placeholder="стать"
				onchange={resetPage}
				options={genders.map((g) => ({ value: String(g.id), label: g.gender }))}
			/>

			<Select bind:value={hasPhoto} placeholder="фотографія" onchange={resetPage} options={PHOTO_OPTIONS} />

			<Select
				bind:value={role}
				placeholder="роль"
				onchange={resetPage}
				options={roles.map((r) => ({ value: String(r.id), label: r.name }))}
			/>

			<Select
				bind:value={faculty}
				placeholder="факультет"
				onchange={resetPage}
				options={faculties.map((f) => ({ value: String(f.id), label: f.name }))}
			/>

			<Select
				bind:value={year}
				placeholder="курс"
				onchange={resetPage}
				options={years.map((y) => ({ value: String(y.id), label: String(y.year) }))}
			/>
		</div>
	</section>

	<section class="card search">
		<h2 class="section-title"><span class="mark">ПОШУК:</span></h2>

		<form onsubmit={submitSearch}>
			<input class="field" type="search" placeholder="введіть ім'я та прізвище..." bind:value={search} />
			<button type="submit" class="search-btn" aria-label="шукати">
				<svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
					<circle cx="10.5" cy="10.5" r="6.5" stroke="currentColor" stroke-width="1.8" />
					<path d="M15.5 15.5L21 21" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
				</svg>
			</button>
		</form>
	</section>

	{#if loading}
		<p class="notice">завантаження...</p>
	{:else if error}
		<p class="notice">{error}</p>
	{:else if lots.length === 0}
		<p class="notice">лоти не знайдено</p>
	{:else}
		<p class="count muted">знайдено лотів: <strong>{totalCount}</strong></p>

		<div class="lots">
			{#each lots as lot (lot.id)}
				<LotCard {lot} />
			{/each}
		</div>

		{#if totalPages > 1}
			<div class="pagination">
				<button class="btn btn-outline" disabled={currentPage === 1} onclick={() => changePage(currentPage - 1)}>
					← попередня
				</button>

				<span class="muted">сторінка <strong>{currentPage}</strong> з <strong>{totalPages}</strong></span>

				<button
					class="btn btn-outline"
					disabled={currentPage === totalPages}
					onclick={() => changePage(currentPage + 1)}
				>
					наступна →
				</button>
			</div>
		{/if}
	{/if}
</div>

<style>
	.filters,
	.search {
		display: flex;
		align-items: center;
		gap: 30px;
	}

	.filters {
		align-items: flex-start;
	}

	.filters .section-title {
		padding-top: 6px;
	}

	.grid {
		flex: 1;
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 12px 26px;
	}

	form {
		flex: 1;
		position: relative;
		display: flex;
	}

	form .field {
		padding-right: 56px;
	}

	.search-btn {
		position: absolute;
		right: 5px;
		top: 50%;
		transform: translateY(-50%);
		display: grid;
		place-items: center;
		width: 34px;
		height: 34px;
		background: var(--lime);
		color: var(--on-lime);
		border: var(--border-thin);
		border-radius: 50%;
		cursor: pointer;
		transition: box-shadow 0.08s ease;
	}

	.search-btn:hover {
		box-shadow: var(--shadow-sm);
	}

	.count {
		margin: 8px 0 0;
	}

	.lots {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
		gap: 22px;
	}

	.pagination {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 20px;
		padding-top: 12px;
	}

	@media (max-width: 1100px) {
		.grid {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 14px 20px;
		}
	}

	@media (max-width: 900px) {
		.filters,
		.search {
			flex-direction: column;
			align-items: stretch;
			gap: 18px;
		}

		.grid {
			grid-template-columns: 1fr;
		}
	}
</style>
