<section class="card">
	<h1 class="section-title"><span class="mark">ПРАВИЛА</span></h1>

	<ol class="rules">
		<li>Участь доступна лише студентам НаУКМА з корпоративною поштою <strong>@ukma.edu.ua</strong>.</li>
		<li>Кожен учасник може виставити <strong>один лот</strong> — власну анкету.</li>
		<li>Мінімальний крок ставки — <strong>10 грн</strong>, максимальна ставка — <strong>10000 грн</strong>.</li>
		<li>Ставку не можна скасувати. Нова ставка перебиває попередню.</li>
		<li>Коментарі мають лишатися поважними. Скарги розглядає організатор.</li>
		<li>Переможець ставки домовляється про побачення з власником лоту напряму.</li>
	</ol>

	<p class="muted">
		Помітили порушення? Напишіть нам через <a href="/contacts">зворотній зв'язок</a>.
	</p>
</section>

<style>
	/* numbered tiles instead of a plain <ol> — matches the card language */
	.rules {
		list-style: none;
		counter-reset: rule;
		margin: 22px 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	li {
		counter-increment: rule;
		display: grid;
		/* fixed number column keeps wrapped lines flush instead of drifting under the badge */
		grid-template-columns: 40px minmax(0, 1fr);
		align-items: start;
		gap: 16px;
		padding: 18px 22px;
		background: var(--surface);
		border: var(--border-thin);
		border-radius: var(--radius);
		box-shadow: var(--shadow-sm);
		line-height: 1.55;
		transition:
			transform 0.1s ease,
			box-shadow 0.1s ease;
	}

	li:hover {
		transform: translate(-2px, -2px);
		box-shadow: var(--shadow-md);
	}

	/* alternate the accent so the stack has rhythm */
	li:nth-child(even)::before {
		background: var(--pink);
		color: #fff;
	}

	li::before {
		content: counter(rule);
		display: grid;
		place-items: center;
		width: 40px;
		height: 40px;
		border: var(--border-thin);
		border-radius: 50%;
		background: var(--lime);
		color: var(--on-lime);
		box-shadow: var(--shadow-sm);
		font-size: 16px;
		font-weight: 800;
		/* nudge onto the first text line */
		margin-top: -2px;
	}

	a {
		color: var(--blue);
		font-weight: 600;
	}

	a:hover {
		text-decoration: underline;
		text-underline-offset: 3px;
	}
</style>
