<script lang="ts">
	import { getFaculties, getGenders, getMajors, getRoles, getYears } from '$lib/api/filters';
	import { deleteProfilePhoto, uploadProfilePhoto } from '$lib/api/lots';
	import { getCurrentUser, updateProfile } from '$lib/api/user';
	import type { Gender, Named, Year } from '$lib/api/types';
	import { auth } from '$lib/stores/auth.svelte';
	import PhotoPicker from '$lib/components/PhotoPicker.svelte';
	import Select from '$lib/components/Select.svelte';

	const toOptions = (items: Named[]) => items.map((i) => ({ value: String(i.id), label: i.name }));

	type ProfileForm = {
		first_name: string;
		last_name: string;
		faculty: string;
		major: string;
		year: string;
		gender: string;
		role: string;
		facebook: string;
		instagram: string;
		discord_id: string;
		soundcloud: string;
	};

	const EMPTY: ProfileForm = {
		first_name: '',
		last_name: '',
		faculty: '',
		major: '',
		year: '',
		gender: '',
		role: '',
		facebook: '',
		instagram: '',
		discord_id: '',
		soundcloud: ''
	};

	let form = $state<ProfileForm>({ ...EMPTY });
	let photo = $state<string | null>(null);
	let email = $state('');

	let loading = $state(true);
	let saving = $state(false);
	let uploading = $state(false);
	let notice = $state<string | null>(null);

	let faculties = $state<Named[]>([]);
	let majors = $state<Named[]>([]);
	let roles = $state<Named[]>([]);
	let years = $state<Year[]>([]);
	let genders = $state<Gender[]>([]);

	const yearOptions = $derived(years.map((y) => ({ value: String(y.id), label: String(y.year) })));
	const genderOptions = $derived(genders.map((g) => ({ value: String(g.id), label: g.gender })));

	$effect(() => {
		void loadProfile();
		void loadOptions();
	});

	// majors depend on the chosen faculty
	$effect(() => {
		const faculty = form.faculty;
		if (!faculty) {
			majors = [];
			return;
		}
		void getMajors(Number(faculty))
			.then((data) => (majors = data))
			.catch((e) => console.error('Помилка завантаження спеціальностей:', e));
	});

	async function loadProfile() {
		loading = true;

		try {
			const user = await getCurrentUser();
			const raw = user as unknown as Record<string, unknown>;

			email = user.email ?? '';
			photo = user.profile_pic ?? null;

			for (const key of Object.keys(EMPTY) as (keyof ProfileForm)[]) {
				const value = raw[key];
				form[key] = value === null || value === undefined ? '' : String(value);
			}

			auth.user = user;
		} catch (e) {
			notice = 'Не вдалося завантажити профіль';
			console.error(e);
		} finally {
			loading = false;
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
			const user = await updateProfile(form);
			auth.user = user;
			notice = 'Профіль збережено';
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка збереження';
		} finally {
			saving = false;
		}
	}

	async function pickPhoto(file: File) {
		uploading = true;
		notice = null;

		try {
			await uploadProfilePhoto(file);
			await loadProfile();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка завантаження фото';
		} finally {
			uploading = false;
		}
	}

	async function removePhoto() {
		uploading = true;
		notice = null;

		try {
			await deleteProfilePhoto();
			await loadProfile();
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка видалення фото';
		} finally {
			uploading = false;
		}
	}
</script>

{#if loading}
	<p class="notice">завантаження...</p>
{:else}
	<section class="card">
		<h1 class="section-title"><span class="mark">ПРОФІЛЬ</span></h1>

		<div class="body">
			<aside>
				<PhotoPicker
					src={photo}
					label="аватар"
					round
					busy={uploading}
					onpick={pickPhoto}
					onremove={removePhoto}
				/>
				{#if email}
					<p class="email muted">{email}</p>
				{/if}
			</aside>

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
						<span>факультет</span>
						<Select bind:value={form.faculty} placeholder="оберіть факультет" options={toOptions(faculties)} />
					</div>

					<div class="pick">
						<span>спеціальність</span>
						<Select
							bind:value={form.major}
							placeholder="оберіть спеціальність"
							disabled={!form.faculty}
							options={toOptions(majors)}
						/>
					</div>

					<div class="pick">
						<span>курс</span>
						<Select bind:value={form.year} placeholder="оберіть курс" options={yearOptions} />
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
						<span>discord</span>
						<input class="field" type="text" bind:value={form.discord_id} placeholder="username" />
					</label>

					<label>
						<span>instagram</span>
						<input class="field" type="url" bind:value={form.instagram} placeholder="https://instagram.com/..." />
					</label>

					<label>
						<span>facebook</span>
						<input class="field" type="url" bind:value={form.facebook} placeholder="https://facebook.com/..." />
					</label>

					<label class="wide">
						<span>soundcloud</span>
						<input class="field" type="url" bind:value={form.soundcloud} placeholder="https://soundcloud.com/..." />
					</label>
				</div>

				{#if notice}
					<p class="msg">{notice}</p>
				{/if}

				<button type="submit" class="btn btn-ink" disabled={saving}>
					{saving ? 'збереження...' : 'зберегти'}
				</button>
			</form>
		</div>
	</section>
{/if}

<style>
	.body {
		display: grid;
		grid-template-columns: 260px minmax(0, 1fr);
		gap: 48px;
		margin-top: 28px;
	}

	.email {
		margin: 16px 0 0;
		text-align: center;
		font-size: 15px;
		word-break: break-all;
	}

	form {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 22px;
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

	@media (max-width: 900px) {
		.body {
			grid-template-columns: 1fr;
			gap: 28px;
		}

		.grid {
			grid-template-columns: 1fr;
		}
	}
</style>
