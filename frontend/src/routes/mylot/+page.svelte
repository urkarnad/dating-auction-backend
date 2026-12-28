<script lang="ts">
	import { IMAGE_ACCEPT } from '$lib/images';
	import {
		addMyLotComment,
		createMyLot,
		deleteLotBackground,
		deleteLotPhoto,
		getMyLot,
		updateMyLot,
		uploadLotBackground,
		uploadLotPhoto
	} from '$lib/api/lots';
	import { ApiError } from '$lib/api/client';
	import { getCurrentUser } from '$lib/api/user';
	import { getFaculties, getGenders, getMajors, getRoles, getYears } from '$lib/api/filters';
	import { photoUrl, type Gender, type Lot, type LotComment, type Named, type Role, type Year } from '$lib/api/types';
	import Comment from '$lib/components/Comment.svelte';
	import LotView from '$lib/components/LotView.svelte';
	import Select from '$lib/components/Select.svelte';
	import ThemeEditor from '$lib/components/ThemeEditor.svelte';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
	import ThemeScope from '$lib/components/ThemeScope.svelte';
	import type { LotTheme } from '$lib/api/types';

	const toOptions = (items: Named[]) => items.map((i) => ({ value: String(i.id), label: i.name }));

	type LotForm = {
		first_name: string;
		last_name: string;
		faculty: string;
		major: string;
		year: string;
		gender: string;
		role: string;
		description: string;
		soundcloud_url: string;
		facebook_url: string;
		instagram_url: string;
	};

	const EMPTY: LotForm = {
		first_name: '',
		last_name: '',
		faculty: '',
		major: '',
		year: '',
		gender: '',
		role: '',
		description: '',
		soundcloud_url: '',
		facebook_url: '',
		instagram_url: ''
	};

	// fields the profile names differently from the lot
	const PROFILE_KEYS: Partial<Record<keyof LotForm, string>> = {
		soundcloud_url: 'soundcloud',
		facebook_url: 'facebook',
		instagram_url: 'instagram'
	};

	let lot = $state<Lot | null>(null);
	let form = $state<LotForm>({ ...EMPTY });
	let exists = $state(false);

	// the lot opens in read-only preview; the form only appears on demand
	let editing = $state(false);

	let theme = $state<LotTheme>({});
	let background = $state<string | null>(null);
	let bgBusy = $state(false);

	let loading = $state(true);
	let saving = $state(false);
	let uploading = $state(false);
	let notice = $state<string | null>(null);

	let faculties = $state<Named[]>([]);
	let majors = $state<Named[]>([]);
	let roles = $state<Role[]>([]);
	let years = $state<Year[]>([]);
	let genders = $state<Gender[]>([]);

	const yearOptions = $derived(years.map((y) => ({ value: String(y.id), label: String(y.year) })));
	// only students have to say where and in which year they study
	const studyOptional = $derived(
		roles.some((r) => String(r.id) === form.role && !r.needs_study_info)
	);
	const optionalMark = $derived(studyOptional ? " (необов'язково)" : '');
	const NOT_SET = { value: '', label: 'не вказано' };
	const orNone = (options: { value: string; label: string }[]) =>
		studyOptional ? [NOT_SET, ...options] : options;

	const genderOptions = $derived(genders.map((g) => ({ value: String(g.id), label: g.gender })));

	const nameOf = (items: Named[], id: unknown) =>
		items.find((i) => String(i.id) === String(id))?.name ?? null;

	// /mylot/ returns faculty, major, role and year as ids (the edit form needs them that way),
	// while LotView renders the names /lots/<id>/ returns — so resolve them before previewing
	const viewLot = $derived(
		lot
			? {
					...lot,
					faculty: nameOf(faculties, lot.faculty),
					major: nameOf(majors, lot.major),
					role: nameOf(roles, lot.role),
					year: years.find((y) => String(y.id) === String(lot!.year))?.year ?? null
				}
			: null
	);

	let photoInput = $state<HTMLInputElement>();
	let commentText = $state('');
	let replyTo = $state<LotComment | null>(null);
	let posting = $state(false);

	const photos = $derived(lot?.photos ?? []);
	const roots = $derived((lot?.comments ?? []).filter((c) => c.parent === null));

	// the backend rejects more than 5 photos per lot
	const PHOTO_LIMIT = 5;
	const photosFull = $derived(photos.length >= PHOTO_LIMIT);

	$effect(() => {
		void load();
		void loadOptions();
	});

	$effect(() => {
		const faculty = form.faculty;
		if (!faculty) {
			majors = [];
			form.major = '';
			return;
		}
		void getMajors(Number(faculty))
			.then((data) => (majors = data))
			.catch((e) => console.error('Помилка завантаження спеціальностей:', e));
	});

	async function load() {
		loading = true;

		try {
			const data = await getMyLot();
			lot = data;
			exists = true;
			theme = data.theme ?? {};
			background = data.background_image ?? null;

			fillForm(data);
		} catch (e) {
			exists = false;
			lot = null;

			// 404 simply means the lot has not been created yet
			if (e instanceof ApiError && e.status === 404) await prefillFromProfile();
			else console.error(e);
		} finally {
			loading = false;
		}
	}

	function fillForm(source: object, keys: Partial<Record<keyof LotForm, string>> = {}) {
		const raw = source as Record<string, unknown>;
		for (const key of Object.keys(EMPTY) as (keyof LotForm)[]) {
			const value = raw[keys[key] ?? key];
			form[key] = value === null || value === undefined ? '' : String(value);
		}
	}

	// saving the lot writes these fields back to the profile, so a blank form would erase them
	async function prefillFromProfile() {
		try {
			fillForm(await getCurrentUser(), PROFILE_KEYS);
		} catch (e) {
			notice = 'Не вдалося підтягнути дані з профілю. Оновіть сторінку.';
			console.error(e);
		}
	}

	async function loadOptions() {
		try {
			[faculties, roles, years, genders] = await Promise.all([
				getFaculties(),
				getRoles(),
				getYears(),
				getGenders()
			]);
		} catch (e) {
			console.error('Помилка завантаження довідників:', e);
		}
	}

	async function save(event: SubmitEvent) {
		event.preventDefault();
		saving = true;
		notice = null;

		try {
			const payload = { ...form, theme };

			if (exists) {
				await updateMyLot(payload);
			} else {
				await createMyLot(payload);
			}
			await load();
			editing = false;
			notice = 'Лот збережено';
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка збереження лоту';
		} finally {
			saving = false;
		}
	}

	async function addPhotos(event: Event) {
		const files = Array.from((event.target as HTMLInputElement).files ?? []);
		if (files.length === 0) return;

		uploading = true;
		notice = null;

		try {
			await uploadLotPhoto(files);
			await load();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка завантаження фото';
		} finally {
			uploading = false;
			if (photoInput) photoInput.value = '';
		}
	}

	async function addBackground(file: File) {
		bgBusy = true;
		notice = null;

		try {
			const result = await uploadLotBackground(file);
			background = result.background_image;
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка завантаження фону';
		} finally {
			bgBusy = false;
		}
	}

	async function removeBackground() {
		bgBusy = true;
		notice = null;

		try {
			await deleteLotBackground();
			background = null;
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка видалення фону';
		} finally {
			bgBusy = false;
		}
	}

	async function removePhoto(id: number) {
		uploading = true;
		notice = null;

		try {
			await deleteLotPhoto(id);
			await load();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка видалення фото';
		} finally {
			uploading = false;
		}
	}

	async function postComment(event: SubmitEvent) {
		event.preventDefault();
		if (!commentText) return;

		posting = true;

		try {
			const body: Record<string, unknown> = { text: commentText };
			if (replyTo) body.parent = replyTo.id;

			await addMyLotComment(body);
			commentText = '';
			replyTo = null;
			await load();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка надсилання коментаря';
		} finally {
			posting = false;
		}
	}
</script>

{#if loading}
	<p class="notice">завантаження...</p>
{:else}
	<div class="stack">
		<section class="card title-card">
			<h1 class="section-title">
				<span class="mark">{exists ? `ЛОТ #${lot?.lot_number ?? lot?.id}` : 'НОВИЙ ЛОТ'}</span>
				{#if exists && lot}
					<span class="who">- {lot.first_name} {lot.last_name}</span>
				{/if}
			</h1>

			{#if exists}
				<button type="button" class="btn" onclick={() => (editing = !editing)}>
					{editing ? 'переглянути лот' : 'редагувати'}
				</button>
			{/if}
		</section>

		{#if exists && lot?.auction_ended}
			<section class="card">
				<strong>Аукціон завершено.</strong>
				{#if lot.offline}
					Ваш лот розіграють на офлайн-аукціоні. Найвища ставка онлайн: {lot.last_bet} грн.
				{:else}
					{lot.winner_name ? `Переможець: ${lot.winner_name}, ${lot.last_bet} грн` : 'Ставок на ваш лот не було.'}
				{/if}
			</section>

			<OfflineNotice />
		{/if}

		{#if exists && viewLot && !editing}
			<ThemeScope {theme} {background}>
				<section class="card">
					<LotView lot={viewLot} />
				</section>
			</ThemeScope>
		{/if}

		{#if editing && exists}
			<section class="card">
				<h2 class="section-title small"><span class="mark">ОФОРМЛЕННЯ</span></h2>
				<p class="muted hint">
					так виглядатиме сторінка вашого лоту для інших. зміни кольорів застосуються після
					збереження анкети.
				</p>

				<ThemeEditor
					bind:theme
					{background}
					busy={bgBusy}
					onupload={addBackground}
					onremove={removeBackground}
				/>
			</section>

			{#if viewLot}
				<ThemeScope {theme} {background}>
					<section class="card">
						<LotView lot={viewLot} />
					</section>
				</ThemeScope>
			{/if}
		{/if}

		{#if editing || !exists}
			<section class="card">
				<h2 class="section-title small"><span class="mark">ФОТО</span></h2>

				<div class="gallery">
					{#each photos as photo, index (index)}
						<figure>
							<img src={photoUrl(photo)} alt="фото {index + 1}" />

							{#if typeof photo !== 'string' && photo.id !== undefined}
								<button
									type="button"
									class="remove"
									disabled={uploading}
									aria-label="видалити фото"
									onclick={() => removePhoto(photo.id as number)}
								>
									×
								</button>
							{/if}
						</figure>
					{:else}
						<p class="muted">фото ще не завантажені</p>
					{/each}
				</div>

				<button
					type="button"
					class="btn"
					disabled={uploading || !exists || photosFull}
					onclick={() => photoInput?.click()}
				>
					{uploading ? 'завантаження...' : 'додати фото'}
				</button>

				{#if !exists}
					<p class="muted hint">спершу збережіть лот, потім додайте фото</p>
				{:else if photosFull}
					<p class="muted hint">досягнуто ліміт: {PHOTO_LIMIT} фото</p>
				{:else}
					<p class="muted hint">{photos.length} / {PHOTO_LIMIT} фото</p>
				{/if}

				<input bind:this={photoInput} type="file" accept={IMAGE_ACCEPT} multiple hidden onchange={addPhotos} />
			</section>

			<section class="card">
				<h2 class="section-title small"><span class="mark">АНКЕТА</span></h2>

				<form onsubmit={save}>
				<div class="grid">
					<label>
						<span>ім'я</span>
						<input class="field" type="text" bind:value={form.first_name} required />
					</label>

					<label>
						<span>прізвище</span>
						<input class="field" type="text" bind:value={form.last_name} required />
					</label>

					<div class="pick">
						<span>факультет{optionalMark}</span>
						<Select bind:value={form.faculty} placeholder="оберіть факультет" options={orNone(toOptions(faculties))} />
					</div>

					<div class="pick">
						<span>спеціальність{optionalMark}</span>
						<Select
							bind:value={form.major}
							placeholder="оберіть спеціальність"
							disabled={!form.faculty}
							options={orNone(toOptions(majors))}
						/>
					</div>

					<div class="pick">
						<span>курс{optionalMark}</span>
						<Select bind:value={form.year} placeholder="оберіть курс" options={orNone(yearOptions)} />
					</div>

					<div class="pick">
						<span>стать</span>
						<Select bind:value={form.gender} placeholder="оберіть стать" options={genderOptions} />
					</div>

					<div class="pick">
						<span>роль</span>
						<Select bind:value={form.role} placeholder="оберіть роль" options={toOptions(roles)} />
					</div>

					<label>
						<span>soundcloud</span>
						<input class="field" type="url" bind:value={form.soundcloud_url} placeholder="https://soundcloud.com/виконавець/пісня" />
						<small class="muted">посилання на пісню, яка відображатиметься у вашому лоті</small>
					</label>

					<label>
						<span>instagram</span>
						<input class="field" type="url" bind:value={form.instagram_url} placeholder="https://instagram.com/..." />
					</label>

					<label>
						<span>facebook</span>
						<input class="field" type="url" bind:value={form.facebook_url} placeholder="https://facebook.com/..." />
					</label>

					<label class="wide">
						<span>про себе</span>
						<textarea class="field area" rows="5" bind:value={form.description} placeholder="розкажіть про себе..."
						></textarea>
					</label>
				</div>

				{#if notice}
					<p class="msg">{notice}</p>
				{/if}

				<button type="submit" class="btn btn-ink" disabled={saving}>
					{saving ? 'збереження...' : exists ? 'зберегти зміни' : 'створити лот'}
				</button>
				</form>
			</section>
		{/if}

		{#if exists}
			<section class="card">
				<h2 class="section-title"><span class="mark">СТАВКИ</span></h2>

				<div class="comments">
					{#each roots as comment (comment.id)}
						<Comment {comment} all={lot?.comments ?? []} onreply={(c) => (replyTo = c)} ondeleted={load} />
					{:else}
						<p class="muted empty">ще немає ставок і коментарів</p>
					{/each}
				</div>

				<form class="comment-form" onsubmit={postComment}>
					{#if replyTo}
						<p class="replying">
							відповідь для <strong>{replyTo.user_name ?? 'Користувач'}</strong>
							<button type="button" class="cancel" onclick={() => (replyTo = null)}>скасувати</button>
						</p>
					{/if}

					<textarea class="field area" rows="3" bind:value={commentText} placeholder="ваша відповідь..."
					></textarea>

					<button type="submit" class="btn" disabled={posting || !commentText}>
						{posting ? 'надсилання...' : 'відповісти'}
					</button>
				</form>
			</section>
		{/if}
	</div>
{/if}

<style>
	.title-card {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 24px;
	}

	.title-card .section-title {
		text-transform: none;
	}

	.who {
		font-weight: 700;
		font-size: 30px;
	}

	.small {
		font-size: 26px;
	}

	.gallery {
		display: flex;
		flex-wrap: wrap;
		gap: 18px;
		margin: 26px 0;
	}

	figure {
		position: relative;
		margin: 0;
		width: 160px;
		height: 160px;
		border-radius: var(--radius-sm);
		overflow: hidden;
		background: var(--sunken);
	}

	figure img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		display: block;
	}

	.remove {
		position: absolute;
		top: 6px;
		right: 6px;
		width: 26px;
		height: 26px;
		display: grid;
		place-items: center;
		border: var(--border-thin);
		border-radius: 50%;
		background: var(--pink);
		color: #fff;
		box-shadow: var(--shadow-sm);
		font-size: 17px;
		line-height: 1;
		cursor: pointer;
		transition: box-shadow 0.08s ease;
	}

	.remove:hover {
		box-shadow: var(--shadow-md);
	}

	.hint {
		margin: 12px 0 0;
		font-size: 15px;
	}

	form {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 22px;
		margin-top: 26px;
	}

	.grid {
		width: 100%;
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 18px 28px;
	}

	label,
	.pick {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	label span,
	.pick span {
		font-size: 15px;
		font-weight: 600;
	}

	.wide {
		grid-column: 1 / -1;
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

	.comments {
		margin: 26px 0 8px;
	}

	.empty {
		padding: 12px 0 20px;
	}

	.comment-form {
		width: 100%;
		padding-top: 26px;
		border-top: var(--border-thin);
	}

	.comment-form .area {
		width: 100%;
	}

	.replying {
		display: flex;
		align-items: center;
		gap: 14px;
		margin: 0;
		font-size: 15px;
	}

	.cancel {
		background: none;
		border: none;
		padding: 0;
		color: var(--blue);
		cursor: pointer;
		text-decoration: underline;
	}

	@media (max-width: 900px) {
		.grid {
			grid-template-columns: 1fr;
		}

		.title-card {
			flex-direction: column;
			align-items: flex-start;
		}
	}
</style>
