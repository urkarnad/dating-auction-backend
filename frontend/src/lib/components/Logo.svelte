<a href="/" class="logo" aria-label="Аукціон побачень">
	<svg class="heart" viewBox="0 0 11 10" aria-hidden="true">
		<!-- pixel heart: each unit is one 1x1 cell -->
		<g fill="currentColor">
			<rect x="2" y="0" width="2" height="1" /><rect x="7" y="0" width="2" height="1" />
			<rect x="1" y="1" width="4" height="1" /><rect x="6" y="1" width="4" height="1" />
			<rect x="0" y="2" width="11" height="3" />
			<rect x="1" y="5" width="9" height="1" />
			<rect x="2" y="6" width="7" height="1" />
			<rect x="3" y="7" width="5" height="1" />
			<rect x="4" y="8" width="3" height="1" />
			<rect x="5" y="9" width="1" height="1" />
		</g>
	</svg>
	<span class="wordmark">АУКЦІОН ПОБАЧЕНЬ</span>
</a>

<style>
	.logo {
		display: inline-flex;
		align-items: center;
		gap: 16px;
	}

	.heart {
		/* whole multiples of the 11x10 grid keep every pixel the same size */
		width: 33px;
		height: 30px;
		color: var(--pink);
		shape-rendering: crispEdges;
		flex: none;
	}

	.wordmark {
		font-family: var(--font-display);
		font-weight: 800;
		font-size: 24px;
		letter-spacing: 0.02em;
		color: var(--blue);
		white-space: nowrap;
	}

	.logo:hover .heart {
		transform: scale(1.12) rotate(-6deg);
	}

	.heart {
		transition: transform 0.12s ease;
	}

	@media (max-width: 900px) {
		.wordmark {
			font-size: 17px;
		}

		.heart {
			width: 22px;
			height: 20px;
		}
	}
</style>
