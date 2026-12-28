<script lang="ts">
	import { getOfflineNotice } from '$lib/api/lots';
	import type { OfflineNotice } from '$lib/api/types';

	let notice = $state<OfflineNotice | null>(null);

	$effect(() => {
		getOfflineNotice()
			.then((data) => (notice = data))
			.catch((e) => console.error('Помилка завантаження запрошення:', e));
	});
</script>

{#if notice?.kind === 'invitation'}
	<section class="card">
		<h2 class="section-title"><span class="mark">ЗАПРОШЕННЯ НА ОФЛАЙН-АУКЦІОН</span></h2>
		<p>Запрошуємо вас на офлайн-частину аукціону! Там розіграють:</p>
		<ul>
			{#each notice.lots as lot (lot.id)}
				<li>
					<a href="/lots/{lot.id}">{lot.is_mine ? 'ваш лот' : 'лот'} #{lot.id}</a>,
					{lot.is_mine ? 'найвища ставка' : 'ваша ставка'}
					{lot.amount} грн
				</li>
			{/each}
		</ul>
		<p class="text">{notice.text || 'Час і місце повідомимо згодом.'}</p>
	</section>
{:else if notice?.kind === 'afterparty'}
	<section class="card">
		<h2 class="section-title"><span class="mark">ОФЛАЙН-ЧАСТИНА ТА АФТЕПАТІ</span></h2>
		<p class="text">{notice.text}</p>
	</section>
{/if}

<style>
	p,
	ul {
		margin: 14px 0 0;
	}

	ul {
		padding-left: 20px;
	}

	a {
		color: var(--blue);
		font-weight: 700;
	}

	/* organisers write it in the admin panel, line breaks included */
	.text {
		white-space: pre-line;
		overflow-wrap: anywhere;
	}
</style>
