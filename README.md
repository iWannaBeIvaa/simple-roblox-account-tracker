# Simple Roblox Tracker

How to set up and start:

1. Install dependencies:

pip install -r requirements.txt

2. Fill in `conf.json`:
- `target_id` - the Roblox user ID you want to track
- `webhook_url` - your Discord webhook URL
- `cookie` - your `.ROBLOSECURITY` cookie value
- `check_interval` - polling interval in seconds (min 30)
- `use_embed` - send messages as embeds (true) or plain text (false)
- `ping_ids` - list of Discord user IDs to ping (e.g. `[123456789, 987654321]`)
- `ping_everyone` - ping @everyone on updates (true/false)
- `ping_here` - ping @here on updates (true/false)

Or just run the script and pick option 3 - it writes the values into `conf.json` for you. You can enter either a user ID or a username in the setup menu.

3. Choose what to track - run `python main.py`, pick option 2 and toggle each event on or off: online notifications, offline notifications, friends, followers, followings, avatar changes, groups `[beta]`.

4. Check the webhook works - pick option 4. You should get a test embed in Discord with the target's info.

5. Start monitoring - pick option 1. Type `0` to stop and return to the menu.

`conf.json` is re-read before every request, so you can change the target, webhook, cookie, interval, pings or tracked events on the fly. If the target changes, the tracker resets its state so you don't get false notifications.

## What it tracks

- 🟢 online - toggle separately from offline
- 🔴 offline - toggle separately from online
- 👤 friend added / removed (new friends come with username and profile headshot)
- 👥 follower added / removed
- ➡️ following added / removed
- 👕 avatar change (by thumbnail, sends the image in the embed)
- 🏰 group joined / left `[beta]` (with group name, icon if the API returns one)

## Pings

You can ping specific users by their Discord ID, or ping `@everyone` / `@here`. This is configured in `conf.json` or via option 3 in the setup menu.

- `ping_ids`: array of Discord user IDs. Example: `[111111111111111111, 222222222222222222]`
- `ping_everyone`: true/false
- `ping_here`: true/false

If multiple pings are enabled, they are combined (e.g. `@everyone <@111111111111111111>`).

## Notes

- `conf.json` holds your cookie and webhook - don't commit a filled-in version.
- the cookie is from **your own** account, not the one you're watching. it's only used for Roblox API requests and never sent to any third-party service.
- interval below 30s isn't allowed, otherwise Roblox may ban you by IP.
- if the target hides their friends, followers or groups, the tracker notices and disables that check automatically.
- groups `[beta]` use an unofficial legacy endpoint - it works, but may break or return 401/429 at any time. the tracker won't crash, it'll just skip the cycle.
- only one image per embed - if several friends/groups arrive at once, only the first icon is shown.