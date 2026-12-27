# Dating Auction Pro

### Team Members
- **Sophia Chernukha**  
- **Daria Spirina**  
- **Dora Hrechko**

---

## Overview
**Dating Auction Pro** — is an updated and improved version of the original project *Dating Auction by FiDo*. 
The goal of this project is to create a more modern, convenient and interactive platform for an annual event.

## Getting Started

You need **Python 3.12**, **Node.js 20+** and **PostgreSQL**. Run every block from the root of the repository.

### First-time setup

1. Install the dependencies:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   (cd frontend && npm install && cp .env.example .env)
   ```

2. Create the settings file with `cp .env.example .env`, then edit `.env`:
   - `SECRET_KEY`: use a new random key, in single quotes. To generate one:
     `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`
   - `DB_NAME`, `DB_USER`, `DB_PASSWORD`: your PostgreSQL database and user
   - `DB_HOST=127.0.0.1`
   - `DISCORD_BOT_URL=http://localhost:5005`
   - `SITE_URL`: the website address. The "Connect Discord" button returns to `<SITE_URL>/discord/callback`, so that exact address must be listed under OAuth2 → Redirects in the Discord Developer Portal (one entry per environment).
   - Azure, Cloudinary and Discord values: ask a teammate. Never commit `.env`.

3. Create an empty PostgreSQL database with the name from `DB_NAME`, then create the tables and an admin account:

   ```bash
   source .venv/bin/activate
   export PYTHONPATH="$PWD"
   cd backend
   python manage.py migrate
   python manage.py createsuperuser
   ```

### Start the servers

Use a separate terminal for each one.

**Backend** (http://localhost:8000):

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD"
cd backend
python manage.py migrate
python manage.py runserver
```

**Frontend** (http://localhost:3000):

```bash
cd frontend
npm run dev
```

**Discord bot** (optional, sends bid notifications, port 5005):

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD"
cd backend
python run_discord_bot.py
```

To stop a server, press `Ctrl+C` in its terminal.

### Run with Docker instead

You only need [Docker Desktop](https://www.docker.com/products/docker-desktop/). It starts the database, backend, frontend and Discord bot together.

1. Create `.env` as in step 2 above. `DB_HOST`, `DB_PORT` and `DISCORD_BOT_URL` can have any value: Docker sets its own.
2. Stop any backend, frontend or bot you started manually (ports 8000 and 3000 must be free).
3. Start everything:

   ```bash
   docker compose up --build
   ```

4. The Docker database is separate from your local one, so create an admin account in it:

   ```bash
   docker compose exec backend python manage.py createsuperuser
   ```

Migrations run automatically when the backend starts. To run without the Discord bot, use `docker compose up --build frontend`.

- Stop: `docker compose down` (the data is kept). Adding `-v` also **deletes the Docker database**.
- Connect to the Docker database from your computer: `localhost:5433`.
- After changing `requirements.txt` or `package.json`, run `docker compose up --build` again.

### Addresses for a deploy

Set these in `.env` on the server; nothing in the code needs changing:

| Variable | Example |
|---|---|
| `SITE_URL` | `https://auction.example.com` |
| `API_URL` | `https://api.auction.example.com` |
| `DEBUG` | `False` |

- Azure app, redirect URI: `<API_URL>/auth/complete/azuread-tenant-oauth2/`
- Discord app, redirect: `<SITE_URL>/discord/callback`

Point both domains at the server, open ports 80 and 443, then run:

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
```

This runs the backend with gunicorn and serves the built site through Caddy, which gets the HTTPS certificates itself. The database is separate from the development one. Run the first command again after every update.

If you host it some other way:

- A proxy in front of the backend must pass the original `Host` header.
- Run `python manage.py collectstatic` so the admin panel has its styles.
- The frontend takes `VITE_API_URL` when it is **built**: Docker Compose fills it from `API_URL`, otherwise set it in `frontend/.env`. Rebuild after changing it.

### Useful pages

- Website: http://localhost:3000
- Admin panel: http://localhost:8000/admin/ (log in with your **email**). Add faculties, majors, roles, years and genders here, otherwise those lists on the website are empty.
- API docs: http://localhost:8000/docs/

---

## Features
- **User Registration** - ability to registrate and take part in an auction.
- **Create your own lot**
- **Place bets** - place a bet on other users` lots.
- **Explore lots** 

## Pages
- **Registration / Login**
- **Home Page**
- **Lot Page**
- **Complaints**
- **Profile**
- **My Lot**
- **Rules**
- **My Bids**
- **Feedback**

---

## Registration / Login
- Header contains a link to **Rules**.  
- Footer contains a link to **Feedback**.  
- Authentication via **Microsoft Office 365**.  
- After successful login or registration, the user is redirected to the **Home Page**.

---

## Home Page
**Header includes:**  
`Auction | My Lot | My Bids | Profile | Rules | Logout`

**Search:**  
- By first name  
- By last name  

**Filters:**  
- Lot price (ascending / descending)  
- Lot creation date  
- Faculty  
- Gender  
- Year of study  
- Photo availability  
- Role  

**Display:**  
- Lots shown with pagination — **12 lots per page** (configurable).

---

## Lot Page
**Displays:**  
- Lot number  
- First name, last name  
- Photos (one at a time, with navigation)  
- Faculty, major, year of study  
- Description  
- Comments and bids (shared section)

**Functionality:**  
- Users can leave comments and bids.  
- Users can reply to other comments or bids.  
- Comments and bids are stored in the same structure.

**Validation rules for bids:**  
- `bid ≥ previous_bid + 10`  
- `bid ≤ 10,000`  
- If it’s just a comment (no bid) → `bid = null`.

---

## Complaints
- Accessible from the **Lot Page**.  
- The user ID of the person being reported is automatically included.  
- To prevent spam, the database stores **who submitted the complaint**.  
- The user selects a **complaint type** from a predefined list.  
- If "Other" is selected, the user can enter a custom text describing the complaint.  
  *(Optionally, a text field can be available for all types.)*

---

## Technologies
- **Backend:** Django, PostgreSQL  
- **Frontend:** React  
- **Auth:** Microsoft Office 365 (Single Tenant)  
- **Third-party API:** SoundCloud integration for user music on lots
- **Additional tools:** Discord bot integration, Outlook email notifications  

---

## SoundCloud Integration
Each user can attach a **SoundCloud track** to their lot.  
The track will appear as an embedded **SoundCloud player** on the lot’s page —  
users can listen directly or open the song on SoundCloud.

![ER model](backend/images/ERmodel.png)