# Hosting the WhatsApp bot on Render

The WhatsApp bot runs on Render as a public webhook. This page covers how the service is set up, how to change it, how to check it, and what to do when it fails.

To run the app on your own machine, use [Quick start](../README.md#quick-start) or [Without Docker](../README.md#without-docker-development) in the README. The meaning of each variable is in the README's [Configuration](../README.md#configuration) section. This page lists only what the Render service needs.

Public URL: https://cyber-thambi.onrender.com
Webhook URL: https://cyber-thambi.onrender.com/api/whatsapp/webhook

## What is hosted, and why only the webhook

The same Docker image serves the web app and the WhatsApp webhook. On the Render host, `PUBLIC_HOST_SUFFIXES` marks requests as public. The backend then answers only `/api/whatsapp/webhook` and returns 404 for every other path. The web app therefore stays on local machines, and Meta can still reach the webhook.

Warning: the suffix is the only thing that hides the web app on the Render URL. The code default is `trycloudflare.com`, so if `PUBLIC_HOST_SUFFIXES` is missing on Render, the web app is served publicly. Check it on every deploy.

## Render service settings

| Setting | Value |
|---|---|
| Service type | Web Service |
| Name | `cyber-thambi` |
| Runtime | Docker |
| Dockerfile | `Dockerfile` at the repo root |
| Repository and branch | this repository, `main` |
| Root directory | empty |
| Instance type | Free |
| Health check path | empty |
| Auto-deploy | on every push to `main` |

- Leave the health check path empty. Every path except the webhook returns 404 on the public host, and the webhook returns 403 to a GET without a valid verify token. A health check on either would fail.
- The server listens on the port that the `CMD` in the Dockerfile sets, `8000`. It does not read `PORT`. Keep `PORT` set to `8000`. Changing `PORT` on Render alone breaks the service; the Dockerfile must change with it.

## Environment variables

Set these in the Render service's Environment settings. Only the variable names are listed here. The real values live in Render, the password manager and the Meta dashboard. Never commit them, and never paste them into chat, issues or docs.

| Name | Purpose | Where the value comes from |
|---|---|---|
| `PORT` | Port the server listens on. Must be `8000` | Fixed: `8000` |
| `PUBLIC_HOST_SUFFIXES` | Host suffix that marks requests as public, so only the webhook is served | Fixed: the Render domain, `onrender.com` |
| `WHATSAPP_ACCESS_TOKEN` | Bearer token the bot uses to send replies through the Graph API | Meta app, WhatsApp, API Setup |
| `WHATSAPP_PHONE_NUMBER_ID` | ID of the phone number that sends replies | Meta app, WhatsApp, API Setup |
| `WHATSAPP_VERIFY_TOKEN` | A random string you choose. The same value must be entered in Meta's callback settings | Generate it yourself. Keep a copy in your password manager |
| `WHATSAPP_APP_SECRET` | Checks the `X-Hub-Signature-256` signature on every webhook POST | Meta app, App settings, Basic |
| `WHATSAPP_GRAPH_VERSION` | Optional Graph API version. The default is `v23.0` | Change only when Meta retires the version |
| `SARVAM_API_KEY` | Turns on speech-to-text for WhatsApp voice notes | Sarvam dashboard, https://dashboard.sarvam.ai |
| `SPOKEN_REPLY` | Optional. `true` also sends a spoken reply to voice notes. Off by default | Your choice. See the README Configuration section |

If any of the four WhatsApp values (`WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`) is empty, the WhatsApp channel is off and the webhook returns 404.

## First deploy

1. Confirm that `main` on GitHub holds the code you want live.
2. In Render, choose New, then Web Service, and connect the repository. Set Runtime to Docker, Branch to `main`, Root Directory to empty and Instance Type to Free.
3. Add the environment variables from the table above. Set `PORT` to `8000` and `PUBLIC_HOST_SUFFIXES` to `onrender.com` before the first public request.
4. Create the service and wait for the build to finish. Check the Logs tab for the server start message.
5. Run the checks in [Verification](#verification).
6. Point Meta's webhook at the service. See [Meta webhook setup](#meta-webhook-setup).
7. Add the keep-awake monitor. See [Keep-awake monitor](#keep-awake-monitor).

## Redeploy and roll back

- To deploy a code change, push to `main`. Render builds and deploys it automatically.
- To redeploy without a code change, for example after you change an environment variable, open the service page and use the Manual Deploy button.
- To roll back, revert the bad commit on `main` with `git revert <commit>` and push. Auto-deploy then builds the reverted code. Render's service page also lists earlier deploys. We have not tested rolling back through that list, so prefer the revert.

## Meta webhook setup

The webhook must be set on the Meta app that owns the access token and the app secret. Events for one app are not delivered to a webhook on another app, so check the app first.

1. Find the app. Ask Meta's `debug_token` endpoint which app the access token belongs to. The response's `data.app_id` is that app's ID.

   ```bash
   curl -s "https://graph.facebook.com/debug_token?input_token=$WHATSAPP_ACCESS_TOKEN&access_token=$WHATSAPP_ACCESS_TOKEN"
   ```

2. Set the callback URL on that app. Use either method.

   - Meta dashboard: WhatsApp, Configuration. Enter the callback URL `https://cyber-thambi.onrender.com/api/whatsapp/webhook` and your `WHATSAPP_VERIFY_TOKEN` under Callback URL and Verify token, then choose Verify and save. Subscribe to the `messages` field.
   - API, when the dashboard is unavailable. Set `WHATSAPP_VERIFY_TOKEN` and `WHATSAPP_APP_SECRET` in your shell first, then replace `<app-id>` in this command:

   ```bash
   curl -s -X POST "https://graph.facebook.com/v23.0/<app-id>/subscriptions" \
     -d "object=whatsapp_business_account" \
     -d "callback_url=https://cyber-thambi.onrender.com/api/whatsapp/webhook" \
     -d "verify_token=$WHATSAPP_VERIFY_TOKEN" \
     -d "fields=messages" \
     -d "access_token=<app-id>|$WHATSAPP_APP_SECRET"
   ```

Before saving a callback, Meta sends a GET to the callback URL with the verify token. The bot answers with the challenge only when the token matches `WHATSAPP_VERIFY_TOKEN` on Render. Otherwise the save fails.

To change the callback later, for example to point it at a laptop tunnel, repeat either method with the new URL. Each app has one callback URL, so while it points elsewhere, Render receives no messages. Point it back at Render when you finish.

## Keep-awake monitor

An UptimeRobot free HTTP(s) monitor requests the webhook URL every 5 minutes. The request keeps the free instance from spinning down.

- The monitor shows "Down". An unauthenticated GET to the webhook returns 403, and the monitor counts that as down. This is expected. The request still reaches the instance, so the instance stays warm.
- E-mail alerts are off. A real outage will not notify anyone, so run the checks in [Verification](#verification) before any live demo.

## Verification

Run these from any machine. Each line prints only the HTTP status code. Set `WHATSAPP_VERIFY_TOKEN` in your shell first, to the same value as on Render. Do not paste it into chat.

```bash
# Web app and API hidden on the public host: all 404
curl -s -o /dev/null -w "%{http_code}\n" https://cyber-thambi.onrender.com/
curl -s -o /dev/null -w "%{http_code}\n" https://cyber-thambi.onrender.com/api/health
curl -s -o /dev/null -w "%{http_code}\n" https://cyber-thambi.onrender.com/api/check

# Webhook verification: wrong token 403, correct token 200 (the body is the challenge)
curl -s -o /dev/null -w "%{http_code}\n" "https://cyber-thambi.onrender.com/api/whatsapp/webhook?hub.mode=subscribe&hub.challenge=1&hub.verify_token=wrong"
curl -s -o /dev/null -w "%{http_code}\n" "https://cyber-thambi.onrender.com/api/whatsapp/webhook?hub.mode=subscribe&hub.challenge=1&hub.verify_token=$WHATSAPP_VERIFY_TOKEN"

# Unsigned POST to the webhook: 403
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://cyber-thambi.onrender.com/api/whatsapp/webhook -H "Content-Type: application/json" -d "{}"
```

A warm response takes 0.2 to 0.6 seconds. The first request after an idle spell takes about a minute while the instance starts. Wait for it, then run the checks again.

The last check that matters is a real message. Send a WhatsApp message to the number and confirm that the bot replies.

## Free plan limits

Render's free plan has these limits:

- The service spins down after 15 minutes with no traffic. The next request takes about 1 minute.
- 750 instance-hours a month and 512 MB of RAM.
- Render may restart the service at any time. Render says the free plan is not for production.

Before a live demo:

1. Run the checks in [Verification](#verification) about 5 minutes before the demo. The first request wakes the instance.
2. Send a test WhatsApp message and wait for the reply.
3. Keep a backup ready: the app running on a laptop, with a Cloudflare quick tunnel to port 8000.

   ```bash
   python -m uvicorn app.main:app --app-dir backend --port 8000   # from the repo root, venv active, after the frontend build (see README)
   cloudflared tunnel --url http://localhost:8000
   ```

   The laptop needs the WhatsApp variables in its local `.env` (see the README Configuration section). `cloudflared` prints a random `https://<name>.trycloudflare.com` address. Point the Meta callback at `https://<name>.trycloudflare.com/api/whatsapp/webhook`, using the method in [Meta webhook setup](#meta-webhook-setup). The quick tunnel address changes each time it starts, so the callback must change with it. The default `PUBLIC_HOST_SUFFIXES` includes `trycloudflare.com`, so the web app is hidden through the tunnel too. Point the callback back at Render after the demo.

## Troubleshooting

Start with the checks in [Verification](#verification). Then match the symptom:

| Symptom | Likely cause | What to do |
|---|---|---|
| No reply to a WhatsApp message | The webhook is set on a different Meta app from the one that owns the access token | Run the `debug_token` call in [Meta webhook setup](#meta-webhook-setup). Compare `data.app_id` with the app that has the callback, and move the callback to the right app |
| Meta says verification failed when you save the callback | The verify token in Meta differs from `WHATSAPP_VERIFY_TOKEN` on Render | Make the two values identical, then save again. Redeploy if you changed the Render value |
| Messages arrive but get no reply, and the app secret was copied from another app or changed in Meta | `WHATSAPP_APP_SECRET` on Render does not match the app that sends the events, so every signed POST is rejected with 403 | Copy the App Secret from App settings, Basic, of the app that has the callback, and update it on Render |
| The webhook path returns 404 | One of the four WhatsApp variables is empty on Render, so the channel is off | Set the missing variables and redeploy |
| The web app loads on the Render URL | `PUBLIC_HOST_SUFFIXES` is missing or wrong | Set it to `onrender.com` and redeploy |
| The first reply after a quiet period is slow or missing | Cold start, about 1 minute | Wake the service with a check, then send the message again |
| The bot stops replying after some time, but the checks pass | The access token has expired. Tokens copied from the API Setup page are temporary | Create a long-lived system user token in Meta, update `WHATSAPP_ACCESS_TOKEN` on Render and redeploy |
| The build fails or the service does not start | A code or Dockerfile error | Read the build log and the Logs tab on the service page, then fix it on `main` |

The Logs tab on the service page is the first place to look, but its view can lag by several minutes. Confirm a fix with a check command and a test message from your phone, not from the log view alone.

## Rotating a leaked token or secret

If a token, the verify token or the app secret leaks, for example by being pasted into a chat or committed to the repository, rotate it:

1. Create a new value in Meta. For the access token, generate a new one. For the app secret, reset it in App settings, Basic. For the verify token, choose a new random string.
2. Update the matching variable on Render: `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET` or `WHATSAPP_VERIFY_TOKEN`.
3. If you changed the verify token, also enter the new value in Meta's Callback URL and verify token fields, then choose Verify and save.
4. Redeploy with the Manual Deploy button, unless Render has already started a new deploy after the variable change. Wait until the service is live.
5. Run the checks in [Verification](#verification) and send a test message.
6. Revoke or delete the old value in Meta. If the value was committed, treat it as public even after you remove it from the history.
