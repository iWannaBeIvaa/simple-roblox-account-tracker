import requests
from datetime import datetime, timezone

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def send_discord(webhook_url, title, description, color=0x00ff00,
                 image_url=None, use_embed=True, ping_text=""):
    if not webhook_url or "discord.com/api/webhooks" not in webhook_url:
        print("[Discord] webhook not set")
        return

    prefix = f"{ping_text} " if ping_text else ""

    if use_embed:
        embed = {
            "title": title,
            "description": description,
            "color": color,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "footer": {"text": "Roblox Tracker"},
        }
        if image_url:
            embed["image"] = {"url": image_url}
        
        payload = {"content": prefix.strip(), "embeds": [embed]}
    else:
        text = f"{prefix}**{title}**\n{description}"
        payload = {"content": text[:2000]}

    try:
        r = requests.post(webhook_url, json=payload, timeout=10)
        if r.status_code not in (200, 204):
            print(f"[Discord] {r.status_code}: {r.text}")
    except Exception as e:
        print(f"[Discord] {e}")


def get_cookies(cookie_value):
    return {".ROBLOSECURITY": cookie_value} if cookie_value else {}


def get_presence(cookies, user_id):
    try:
        r = requests.post("https://presence.roblox.com/v1/presence/users",
                          json={"userIds": [user_id]}, headers=HEADERS,
                          cookies=cookies, timeout=10)
        if r.status_code == 200:
            presences = r.json().get("userPresences", [])
            if presences:
                p = presences[0]
                return p.get("userPresenceType", 0), p.get("lastLocation", "")
    except Exception as e:
        print(f"[Presence] {e}")
    return None, None


def get_friends(cookies, user_id):
    try:
        r = requests.get(f"https://friends.roblox.com/v1/users/{user_id}/friends",
                         headers=HEADERS, cookies=cookies, timeout=10)
        if r.status_code == 200:
            return {str(f["id"]) for f in r.json().get("data", [])}
        if r.status_code in (401, 403):
            return None
    except Exception as e:
        print(f"[Friends] {e}")
    return None


def get_followers(cookies, user_id):
    all_followers = set()
    cursor = ""
    while True:
        url = f"https://friends.roblox.com/v1/users/{user_id}/followers"
        params = {"limit": 100, "sortOrder": "Asc"}
        if cursor:
            params["cursor"] = cursor
        try:
            r = requests.get(url, params=params, headers=HEADERS, cookies=cookies, timeout=10)
            if r.status_code == 200:
                data = r.json()
                for f in data.get("data", []):
                    all_followers.add(str(f["id"]))
                cursor = data.get("nextPageCursor")
                if not cursor:
                    break
            elif r.status_code in (401, 403):
                return None
            else:
                break
        except Exception as e:
            print(f"[Followers] {e}")
            break
    return all_followers


def get_followings(cookies, user_id):
    all_followings = set()
    cursor = ""
    while True:
        url = f"https://friends.roblox.com/v1/users/{user_id}/followings"
        params = {"limit": 100, "sortOrder": "Asc"}
        if cursor:
            params["cursor"] = cursor
        try:
            r = requests.get(url, params=params, headers=HEADERS, cookies=cookies, timeout=10)
            if r.status_code == 200:
                data = r.json()
                for f in data.get("data", []):
                    all_followings.add(str(f["id"]))
                cursor = data.get("nextPageCursor")
                if not cursor:
                    break
            elif r.status_code in (401, 403):
                return None
            else:
                break
        except Exception as e:
            print(f"[Followings] {e}")
            break
    return all_followings


def get_avatar_url(cookies, user_id):
    try:
        r = requests.get(
            f"https://thumbnails.roblox.com/v1/users/avatar?"
            f"userIds={user_id}&size=420x420&format=Png&isCircular=false",
            headers=HEADERS, cookies=cookies, timeout=10)
        if r.status_code == 200:
            items = r.json().get("data", [])
            if items:
                return items[0].get("imageUrl")
    except Exception as e:
        print(f"[Avatar] {e}")
    return None


def get_usernames_by_ids(ids):
    if not ids:
        return {}
    try:
        r = requests.post("https://users.roblox.com/v1/users",
                          json={"userIds": [int(i) for i in ids]},
                          headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return {str(u["id"]): u.get("name", "?") for u in r.json().get("data", [])}
    except Exception as e:
        print(f"[Usernames] {e}")
    return {}


def get_user_headshots(user_ids):
    if not user_ids:
        return {}
    ids_str = ",".join(str(i) for i in user_ids)
    url = (f"https://thumbnails.roblox.com/v1/users/avatar-headshot?"
           f"userIds={ids_str}&size=150x150&format=Png&isCircular=false")
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json().get("data", [])
            return {str(item["targetId"]): item.get("imageUrl") for item in data}
    except Exception as e:
        print(f"[Headshots] {e}")
    return {}


def get_user_info(cookies, user_id):
    try:
        r = requests.get(f"https://users.roblox.com/v1/users/{user_id}",
                         headers=HEADERS, cookies=cookies, timeout=10)
        if r.status_code == 200:
            data = r.json()
            return {"name": data.get("name", "?"),
                    "display_name": data.get("displayName", "?")}
    except Exception as e:
        print(f"[UserInfo] {e}")
    return {"name": "?", "display_name": "?"}


def get_groups(cookies, user_id):
    url = f"https://groups.roblox.com/v2/users/{user_id}/groups/roles"
    params = {
        "includeLocked": "false",
        "includeNotificationPreferences": "false",
        "discoveryType": "0",
    }
    try:
        r = requests.get(url, params=params, headers=HEADERS, cookies=cookies, timeout=10)
        if r.status_code == 200:
            data = r.json().get("data", [])
            return {str(item["group"]["id"]) for item in data}
        if r.status_code in (401, 403):
            return None
    except Exception as e:
        print(f"[Groups] {e}")
    return None


def get_group_details(group_ids):
    if not group_ids:
        return {}
    ids_str = ",".join(str(i) for i in group_ids)
    url = f"https://groups.roblox.com/v2/groups?groupIds={ids_str}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            details = {}
            for g in r.json().get("data", []):
                gid = str(g["id"])
                icon = g.get("emblemUrl") or g.get("thumbnail") or g.get("icon")
                details[gid] = {"name": g.get("name", "?"), "icon": icon}
            return details
    except Exception as e:
        print(f"[GroupDetails] {e}")
    return {}


def get_user_id_by_username(username):
    if not username:
        return None
    url = "https://users.roblox.com/v1/usernames/users"
    payload = {
        "usernames": [username],
        "excludeBannedUsers": True
    }
    try:
        r = requests.post(url, json=payload, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json().get("data", [])
            if data:
                return data[0]["id"]
    except Exception as e:
        print(f"[UsernameResolve] {e}")
    return None