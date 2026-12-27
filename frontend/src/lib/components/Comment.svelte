<script lang="ts">
	import type { LotComment } from '$lib/api/types';
	import Self from './Comment.svelte';

	let {
		comment,
		all,
		onreply,
		depth = 0
	}: {
		comment: LotComment;
		all: LotComment[];
		onreply: (comment: LotComment) => void;
		depth?: number;
	} = $props();

	const replies = $derived(all.filter((c) => c.parent === comment.id));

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
			<span class="who">{comment.user_name ?? 'Користувач'}</span>
			<span class="when muted">{when}</span>
		</div>

		{#if comment.user_info}
			<small class="muted">{comment.user_info}</small>
		{/if}

		{#if comment.text}
			<p class="text">{comment.text}</p>
		{/if}

		<button type="button" class="reply-btn" onclick={() => onreply(comment)}>відповісти</button>
	</div>

	{#if comment.bid}
		<div class="bid" class:cancelled={comment.bid_cancelled}>
			<span class="bid-label">{comment.bid_cancelled ? 'скасовано' : 'ставка'}</span>
			<span class="bid-value">{comment.bid} <small>грн</small></span>
		</div>
	{/if}
</div>

{#each replies as child (child.id)}
	<Self comment={child} {all} {onreply} depth={depth + 1} />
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
