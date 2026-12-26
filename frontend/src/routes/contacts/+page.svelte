<script lang="ts">
	import { auth } from '$lib/stores/auth.svelte';
</script>

<section class="card">
	<h1 class="section-title"><span class="mark">ЗВОРОТНІЙ ЗВ'ЯЗОК</span></h1>

	<p class="lead">
		Питання, пропозиції чи проблема з лотом — пишіть, ми відповімо.
	</p>

	<div class="links">
		<a class="btn" href="mailto:fido@ukma.edu.ua">fido@ukma.edu.ua</a>

		{#if auth.isAuthenticated}
			<a class="btn btn-outline" href="/complaints">подати скаргу</a>
		{/if}
	</div>
</section>

<style>
	.lead {
		margin: 24px 0 28px;
		font-size: 19px;
		max-width: 60ch;
	}

	.links {
		display: flex;
		flex-wrap: wrap;
		gap: 16px;
	}

	.btn {
		display: inline-block;
		padding: 13px 24px;
	}
</style>
