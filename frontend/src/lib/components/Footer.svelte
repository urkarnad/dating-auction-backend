<footer class="footer page">
	<span>made by FIdo</span>
	<a href="/contacts">зворотній зв'язок</a>
</footer>

<style>
	.footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 20px;
		margin-top: 40px;
		padding-top: 18px;
		padding-bottom: 24px;
		font-size: 14px;
		font-weight: 600;
	}

	a {
		padding: 4px 10px;
		border: var(--bw-thin) solid transparent;
		border-radius: 999px;
		transition:
			transform 0.08s ease,
			box-shadow 0.08s ease,
			border-color 0.08s ease;
	}

	a:hover {
		border-color: var(--edge);
		transform: translate(-1px, -1px);
		box-shadow: var(--shadow-sm);
	}
</style>
