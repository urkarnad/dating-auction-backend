<script lang="ts">
	import { getFaculties, getGenders, getMajors, getRoles, getYears } from '$lib/api/filters';
	import { deleteProfilePhoto, uploadProfilePhoto } from '$lib/api/lots';
	import { disconnectDiscord, getDiscordUrl } from '$lib/api/discord';
	import { disableEmail, enableEmail } from '$lib/api/notifications';
	import { getCurrentUser, updateProfile } from '$lib/api/user';
	import type { Gender, Named, Role, Year } from '$lib/api/types';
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
		soundcloud: ''
	};

	let form = $state<ProfileForm>({ ...EMPTY });
	let savedForm = '';
	let photo = $state<string | null>(null);
	let email = $state('');
	let discordId = $state<string | null>(null);
	let discordBusy = $state(false);
	let emailOn = $state(false);
	let emailBusy = $state(false);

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

	$effect(() => {
		void loadProfile();
		void loadOptions();
	});

	// majors depend on the chosen faculty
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

	async function loadProfile() {
		loading = true;

		try {
			const user = await getCurrentUser();
			const raw = user as unknown as Record<string, unknown>;

			email = user.email ?? '';
			photo = user.profile_pic ?? null;
			discordId = user.discord_id ?? null;
			emailOn = user.email_notifications ?? false;

			for (const key of Object.keys(EMPTY) as (keyof ProfileForm)[]) {
				const value = raw[key];
				form[key] = value === null || value === undefined ? '' : String(value);
			}
			savedForm = JSON.stringify(form);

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
			savedForm = JSON.stringify(form);
			notice = 'Профіль збережено';
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Помилка збереження';
		} finally {
			saving = false;
		}
	}

	async function linkDiscord() {
		// going to Discord leaves the page, which would drop unsaved edits
		if (JSON.stringify(form) !== savedForm) {
			notice = 'Спершу збережіть зміни в профілі, а потім підключіть Discord';
			return;
		}

		discordBusy = true;
		notice = null;

		try {
			window.location.href = (await getDiscordUrl()).url;
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Не вдалося підключити Discord';
			discordBusy = false;
		}
	}

	async function unlinkDiscord() {
		discordBusy = true;
		notice = null;

		try {
			await disconnectDiscord();
			discordId = null;
			notice = 'Discord відключено';
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Не вдалося відключити Discord';
		} finally {
			discordBusy = false;
		}
	}

	async function toggleEmail() {
		emailBusy = true;
		notice = null;

		try {
			if (emailOn) {
				await disableEmail();
				notice = 'Сповіщення на пошту вимкнено';
			} else {
				const { email: address } = await enableEmail();
				notice = `Сповіщення увімкнено. Ми надіслали лист на ${address}`;
			}
			emailOn = !emailOn;
		} catch (e) {
			notice = e instanceof Error ? e.message : 'Не вдалося змінити сповіщення';
		} finally {
			emailBusy = false;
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

					<div class="pick">
						<span>discord-сповіщення</span>
						{#if discordId}
							<button type="button" class="btn btn-outline" disabled={discordBusy} onclick={unlinkDiscord}>
								підключено ✓ відключити
							</button>
						{:else}
							<button type="button" class="btn btn-outline" disabled={discordBusy} onclick={linkDiscord}>
								підключити Discord
							</button>
						{/if}
					</div>

					<div class="pick">
						<span>сповіщення на пошту (Outlook)</span>
						<button type="button" class="btn btn-outline" disabled={emailBusy} onclick={toggleEmail}>
							{emailBusy ? 'зачекайте...' : emailOn ? 'увімкнено ✓ вимкнути' : 'увімкнути'}
						</button>
					</div>

					<label>
						<span>instagram</span>
						<input class="field" type="url" bind:value={form.instagram} placeholder="https://instagram.com/..." />
					</label>

					<label>
						<span>facebook</span>
						<input class="field" type="url" bind:value={form.facebook} placeholder="https://facebook.com/..." />
					</label>

					<label>
						<span>soundcloud</span>
						<input class="field" type="url" bind:value={form.soundcloud} placeholder="https://soundcloud.com/виконавець/пісня" />
						<small class="muted">посилання на пісню, яка відображатиметься у вашому лоті</small>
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
