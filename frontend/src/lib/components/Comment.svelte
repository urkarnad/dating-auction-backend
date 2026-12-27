<script lang="ts">
	import { deleteComment } from '$lib/api/lots';
	import type { LotComment } from '$lib/api/types';
	import { auth } from '$lib/stores/auth.svelte';
	import Self from './Comment.svelte';

	let {
		comment,
		all,
		onreply,
		ondeleted,
		depth = 0
	}: {
		comment: LotComment;
		all: LotComment[];
		onreply: (comment: LotComment) => void;
		ondeleted: () => void;
		depth?: number;
	} = $props();

	const replies = $derived(all.filter((c) => c.parent === comment.id));

	const isAdmin = $derived(!!auth.user?.is_staff);
	// an admin takes only the text off a bid; authors can't remove a bid at all
	const canDelete = $derived(
		isAdmin
			? !comment.bid || !!comment.text
			: !comment.bid && !comment.is_deleted && comment.user_id === auth.user?.id
	);

	let deleting = $state(false);
	let error = $state<string | null>(null);

	async function remove() {
		const question = !isAdmin
			? 'Видалити ваш коментар?'
			: comment.bid
				? 'Видалити текст коментаря? Ставка залишиться.'
				: replies.length > 0
					? 'Видалити коментар разом з усіма відповідями?'
					: 'Видалити коментар?';
		if (!confirm(question)) return;

		deleting = true;
		error = null;

		try {
			await deleteComment(comment.id);
			ondeleted();
		} catch (e) {
			error = e instanceof Error ? e.message : 'Не вдалося видалити коментар';
		} finally {
			deleting = false;
		}
	}

	const when = $derived(
		new Date(comment.created_at).toLocaleString('uk-UA', {
			day: '2-digit',
			month: '2-digit',
			hour: '2-digit',
			minute: '2-digit'
		})
	);
</script>

<div class="row" class:reply={depth > 0}>
	<div class="avatar">
		{#if comment.user_avatar}
			<img src={comment.user_avatar} alt={comment.user_name ?? 'Користувач'} />
		{/if}
	</div>

	<div class="body">
		<div class="head">
			{#if comment.user_lot}
				<a class="who" href="/lots/{comment.user_lot}" title="переглянути лот">{comment.user_name ?? 'Користувач'}</a>
			{:else}
				<span class="who">{comment.user_name ?? 'Користувач'}</span>
			{/if}
			<span class="when muted">{when}</span>
		</div>

		{#if comment.user_info}
			<small class="muted">{comment.user_info}</small>
		{/if}

		{#if comment.is_deleted}
			<p class="text muted removed">коментар був видалений</p>
		{:else if comment.text}
			<p class="text">{comment.text}</p>
		{/if}

		<div class="actions">
			{#if !comment.is_deleted}
				<button type="button" class="reply-btn" onclick={() => onreply(comment)}>відповісти</button>
			{/if}
			{#if canDelete}
				<button type="button" class="reply-btn" disabled={deleting} onclick={remove}>
					{comment.bid ? 'видалити текст' : 'видалити'}
				</button>
			{/if}
		</div>

		{#if error}
			<small class="muted">{error}</small>
		{/if}
	</div>

	{#if comment.bid}
		<div class="bid" class:cancelled={comment.bid_cancelled}>
			<span class="bid-label">{comment.bid_cancelled ? 'скасовано' : 'ставка'}</span>
			<span class="bid-value">{comment.bid} <small>грн</small></span>
		</div>
	{/if}
</div>

{#each replies as child (child.id)}
	<Self comment={child} {all} {onreply} {ondeleted} depth={depth + 1} />
{/each}

<style>
	.row {
		display: grid;
		grid-template-columns: 40px 1fr auto;
		align-items: center;
		gap: 14px;
		padding: 14px 0;
	}

	.row + :global(.row) {
		border-top: 1px dashed var(--sunken);
	}

	.reply {
		margin-left: 40px;
		border-left: var(--border-thin);
		padding-left: 18px;
	}

	.avatar {
		width: 40px;
		height: 40px;
		border: var(--border-thin);
		border-radius: 50%;
		background: var(--sunken);
		overflow: hidden;
	}

	.avatar img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		display: block;
	}

	.head {
		display: flex;
		align-items: baseline;
		flex-wrap: wrap;
		gap: 10px;
	}

	.who {
		font-weight: 700;
	}

	a.who {
		color: var(--blue);
	}

	a.who:hover {
		text-decoration: underline;
		text-underline-offset: 3px;
	}

	/* the bid sits off to the side, as its own object — it is the point of the thread */
	.bid {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 2px;
		min-width: 150px;
		padding: 10px 18px;
		border: var(--border);
		border-radius: var(--radius-sm);
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
		white-space: nowrap;
	}

	.cancelled {
		background: var(--sunken);
		color: var(--ink-soft);
		box-shadow: none;
	}

	.cancelled .bid-value {
		text-decoration: line-through;
	}

	.bid-label {
		font-size: 15px;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-weight: 800;
	}

	.bid-value {
		font-size: 22px;
		font-weight: 800;
		line-height: 1.1;
	}

	.bid-value small {
		font-size: 13px;
		font-weight: 700;
	}

	.when {
		font-size: 12px;
	}

	.text {
		margin: 5px 0 6px;
	}

	.actions {
		display: flex;
		gap: 14px;
	}

	.removed {
		font-style: italic;
	}

	.reply-btn {
		background: none;
		border: none;
		padding: 0;
		color: var(--ink-soft);
		font-size: 12px;
		font-weight: 600;
		cursor: pointer;
	}

	.reply-btn:hover {
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 3px;
	}

	@media (max-width: 900px) {
		.row {
			grid-template-columns: 40px 1fr;
		}

		/* the bid drops under the comment rather than squeezing it */
		.bid {
			grid-column: 2 / -1;
			align-items: flex-start;
			min-width: 0;
		}

		.reply {
			margin-left: 16px;
			padding-left: 12px;
		}
	}
</style>
