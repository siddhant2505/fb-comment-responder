# Facebook Page Automated Comment Responder

An automated Facebook Page comment responder powered by GitHub Actions. Keeps your Facebook Page responsive while adhering to strict anti-spam limits to protect your Page's reputation and avoid account restrictions.

---

## Key Features & Safety Guardrails

- **25+ Dynamic Variations**: Rotates between natural, human-sounding replies to prevent pattern-matching by spam filters.
- **Personalized with First Name**: Automatically extracts the commenter's first name for a natural tone.
- **Emoji-Only Filtering**: Automatically ignores comments that only contain emojis or punctuation.
- **Self-Comment Prevention**: Validates the author ID against your Page ID to eliminate infinite reply loops.
- **Random Cadence & Delays**: Introduces random 30 to 90-second delays between replies.
- **Volume Capping**: Caps maximum replies per run (default: 5) to stay within Facebook's hourly velocity limits.
- **Controlled Link Ratio**: Only attaches promotional links to approximately 1 out of 3 comments (or when commenters explicitly ask for info/links).
- **Persistent State**: Keeps track of processed comments in `state.json` directly within the repository, ensuring zero duplicate replies.

---

## Setup Guide

### 1. Create Meta Developer App & Get Credentials

1. Go to [Meta for Developers](https://developers.facebook.com/) and create a new App (Type: **Business** or **Other**).
2. Add the **Facebook Login** product.
3. Go to the [Graph API Explorer](https://developers.facebook.com/tools/explorer/):
   - Select your App.
   - Under **User or Page**, select **Get Page Access Token** and choose your Page.
   - Add the following permissions:
     - `pages_read_engagement`
     - `pages_manage_posts`
     - `pages_read_user_content`
   - Click **Generate Access Token**.
4. **Convert to Long-Lived Page Token**:
   - Standard explorer tokens expire after 1 hour.
   - Use Meta's Access Token Tool or make a GET request to exchange your short-lived token:
     ```text
     GET https://graph.facebook.com/v20.0/oauth/access_token?grant_type=fb_exchange_token&client_id={APP_ID}&client_secret={APP_SECRET}&fb_exchange_token={SHORT_LIVED_TOKEN}
     ```
   - Then fetch your Page tokens using the resulting token:
     ```text
     GET https://graph.facebook.com/v20.0/me/accounts?access_token={LONG_LIVED_USER_TOKEN}
     ```
   - The token returned next to your Page name is your **Never-Expiring Page Access Token**.
5. Note your **Page ID** (available under Page Settings > About, or from the `/me/accounts` call).

---

### 2. Configure GitHub Repository Secrets

In your GitHub repository:
1. Navigate to **Settings** > **Secrets and variables** > **Actions**.
2. Click **New repository secret** and add:
   - `FB_PAGE_ACCESS_TOKEN`: Your long-lived Page access token.
   - `FB_PAGE_ID`: Your Facebook Page ID.
   - `TARGET_LINK`: (Optional) The link you want to share in ~1 in 3 comments (e.g., `https://yourdomain.com`).

#### Optional Variables (Settings > Variables > Actions):
- `MAX_REPLIES_PER_RUN`: Number of comments to answer per scheduled execution (Default: `5`).
- `MIN_DELAY_SECONDS`: Minimum delay between replies (Default: `30`).
- `MAX_DELAY_SECONDS`: Maximum delay between replies (Default: `90`).
- `REPLY_PROBABILITY`: Probability of answering non-keyword comments (Default: `0.65`).
- `LINK_RATIO`: Fraction of replies that include your link (Default: `0.33`).

---

### 3. Execution & GitHub Actions

The workflow runs automatically every 10 minutes via GitHub Actions schedule (`.github/workflows/responder.yml`).

To trigger a manual run:
1. Go to the **Actions** tab in GitHub.
2. Select **Facebook Page Auto Responder** from the left sidebar.
3. Click **Run workflow**. You can select `dry_run: true` to test without actually posting comments.

---

### 4. Real-Time Webhook Alternative (Optional)

If you require instant real-time replies rather than 10-minute cron intervals:
- Deploy the provided FastAPI application in `webhook/app.py` to Render, Railway, or Vercel.
- In Meta Developer Dashboard under **Webhooks**, subscribe to **Page** > **feed** and enter your server URL (`https://your-domain.com/webhook`) and verify token.
