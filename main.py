import json
import time
import threading
from pathlib import Path

from roblox_api import (
    send_discord,
    get_cookies,
    get_presence,
    get_friends,
    get_followers,
    get_followings,
    get_avatar_url,
    get_usernames_by_ids,
    get_user_headshots,
    get_user_info,
    get_groups,
    get_group_details,
    get_user_id_by_username,
)

CONF_FILE = Path("conf.json")


def default_conf():
    return {
        "target_id": 0,
        "webhook_url": "",
        "cookie": "",
        "check_interval": 90,
        "track_online": True,
        "track_offline": True,
        "track_friends": True,
        "track_followers": False,
        "track_followings": False,
        "track_avatar": True,
        "track_groups": False,
        "use_embed": True,
        "ping_ids": [],
        "ping_everyone": False,
        "ping_here": False,
    }


def load_conf():
    if not CONF_FILE.exists():
        save_conf(default_conf())
        return default_conf()
    try:
        conf = json.loads(CONF_FILE.read_text(encoding="utf-8"))
    except Exception:
        return default_conf()

    if "track_presence" in conf:
        old = bool(conf.pop("track_presence"))
        conf.setdefault("track_online", old)
        conf.setdefault("track_offline", old)

    for k, v in default_conf().items():
        conf.setdefault(k, v)
    return conf


def save_conf(conf):
    CONF_FILE.write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")


class Tracker:
    def __init__(self, conf):
        self.lock = threading.Lock()
        self.stop_flag = False
        self.conf = conf
        self._apply(conf, init=True)

    def _apply(self, conf, init=False):
        old_target = getattr(self, "target_id", None)
        self.conf = conf
        self.target_id = conf.get("target_id")
        self.webhook_url = conf.get("webhook_url", "")
        self.cookies = get_cookies(conf.get("cookie", ""))
        self.interval = max(30, int(conf.get("check_interval", 90)))

        self.track_online = bool(conf.get("track_online", True))
        self.track_offline = bool(conf.get("track_offline", True))
        self.track_friends_cfg = bool(conf.get("track_friends", True))
        self.track_followers_cfg = bool(conf.get("track_followers", False))
        self.track_followings_cfg = bool(conf.get("track_followings", False))
        self.track_avatar = bool(conf.get("track_avatar", True))
        self.track_groups_cfg = bool(conf.get("track_groups", False))
        self.use_embed = bool(conf.get("use_embed", True))
        
        self.ping_ids = conf.get("ping_ids", [])
        self.ping_everyone = bool(conf.get("ping_everyone", False))
        self.ping_here = bool(conf.get("ping_here", False))

        pings = []
        if self.ping_everyone:
            pings.append("@everyone")
        if self.ping_here:
            pings.append("@here")
        for uid in self.ping_ids:
            pings.append(f"<@{uid}>")
        self.ping_text = " ".join(pings)

        self.track_presence = self.track_online or self.track_offline

        if init or old_target != self.target_id:
            self.last_presence, _ = get_presence(self.cookies, self.target_id) \
                if self.track_presence else (None, None)
            
            self.last_friends = get_friends(self.cookies, self.target_id) \
                if self.track_friends_cfg else None
            
            self.last_followers = get_followers(self.cookies, self.target_id) \
                if self.track_followers_cfg else None
                
            self.last_followings = get_followings(self.cookies, self.target_id) \
                if self.track_followings_cfg else None
                
            self.last_avatar = get_avatar_url(self.cookies, self.target_id) \
                if self.track_avatar else None
            
            self.last_groups = get_groups(self.cookies, self.target_id) \
                if self.track_groups_cfg else None

            self.track_friends = self.track_friends_cfg and self.last_friends is not None
            self.track_followers = self.track_followers_cfg and self.last_followers is not None
            self.track_followings = self.track_followings_cfg and self.last_followings is not None
            self.track_groups = self.track_groups_cfg and self.last_groups is not None

            flags = []
            if self.track_online: flags.append("online")
            if self.track_offline: flags.append("offline")
            
            if self.track_friends: flags.append("friends")
            elif self.track_friends_cfg: flags.append("friends(hidden)")
            
            if self.track_followers: flags.append("followers")
            elif self.track_followers_cfg: flags.append("followers(hidden)")
            
            if self.track_followings: flags.append("followings")
            elif self.track_followings_cfg: flags.append("followings(hidden)")
            
            if self.track_avatar: flags.append("avatar")
            
            if self.track_groups: flags.append("groups[beta]")
            elif self.track_groups_cfg: flags.append("groups[beta](hidden)")

            mode = "embed" if self.use_embed else "plain"
            print(f"[i] target: {self.target_id} | interval: {self.interval}s | "
                  f"mode: {mode} | tracking: {', '.join(flags) if flags else 'nothing'}")
        else:
            print(f"[i] config updated, same target ({self.target_id})")

    def refresh_conf(self):
        fresh = load_conf()
        if fresh != self.conf:
            print("[i] conf.json changed, applying")
            self._apply(fresh)

    def stop(self):
        self.stop_flag = True

    def _sleep(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if self.stop_flag:
                return
            time.sleep(0.5)

    def _notify_user_list(self, title, added, removed, color):
        if added:
            names = get_usernames_by_ids(added)
            avatars = get_user_headshots(added)
            lines = []
            for uid in added:
                name = names.get(uid, "?")
                icon = avatars.get(uid)
                if icon:
                    lines.append(f"[{name}](https://www.roblox.com/users/{uid}/profile) - `{uid}`")
                else:
                    lines.append(f"**{name}** - `{uid}`")
            send_discord(self.webhook_url, title,
                         "\n".join(lines), color=color,
                         image_url=list(avatars.values())[0] if avatars else None,
                         use_embed=self.use_embed, ping_text=self.ping_text)

        if removed:
            send_discord(self.webhook_url, title.replace("New", "Removed"),
                         "\n".join(f"`{uid}`" for uid in removed),
                         color=0xe67e22, use_embed=self.use_embed, ping_text=self.ping_text)

    def run(self):
        print("[i] monitoring started, '0' - stop")
        while not self.stop_flag:
            self._sleep(self.interval)
            if self.stop_flag:
                break

            self.refresh_conf()

            if self.track_presence:
                cur_presence, location = get_presence(self.cookies, self.target_id)
                if cur_presence is not None and self.last_presence is not None \
                        and cur_presence != self.last_presence:
                    came_online = cur_presence > 0 and self.last_presence == 0
                    went_offline = cur_presence == 0 and self.last_presence > 0

                    if came_online and self.track_online:
                        status = "online" if cur_presence == 1 else f"playing: {location}"
                        send_discord(self.webhook_url, "Online", f"now **{status}**",
                                     use_embed=self.use_embed, ping_text=self.ping_text)
                    elif went_offline and self.track_offline:
                        send_discord(self.webhook_url, "Offline", "went offline",
                                     color=0xff0000, use_embed=self.use_embed, ping_text=self.ping_text)

                    self.last_presence = cur_presence

            if self.track_friends:
                cur_friends = get_friends(self.cookies, self.target_id)
                if cur_friends is not None:
                    added = cur_friends - self.last_friends
                    removed = self.last_friends - cur_friends
                    self._notify_user_list("New friend", added, removed, 0x3498db)
                    self.last_friends = cur_friends

            if self.track_followers:
                cur_followers = get_followers(self.cookies, self.target_id)
                if cur_followers is not None:
                    added = cur_followers - self.last_followers
                    removed = self.last_followers - cur_followers
                    self._notify_user_list("New follower", added, removed, 0x9b59b6)
                    self.last_followers = cur_followers

            if self.track_followings:
                cur_followings = get_followings(self.cookies, self.target_id)
                if cur_followings is not None:
                    added = cur_followings - self.last_followings
                    removed = self.last_followings - cur_followings
                    self._notify_user_list("New following", added, removed, 0x1abc9c)
                    self.last_followings = cur_followings

            if self.track_avatar:
                cur_avatar = get_avatar_url(self.cookies, self.target_id)
                if cur_avatar and self.last_avatar and cur_avatar != self.last_avatar:
                    send_discord(self.webhook_url, "Avatar changed",
                                 "user changed their avatar", color=0x9b59b6,
                                 image_url=cur_avatar, use_embed=self.use_embed, ping_text=self.ping_text)
                if cur_avatar:
                    self.last_avatar = cur_avatar

            if self.track_groups:
                cur_groups = get_groups(self.cookies, self.target_id)
                if cur_groups is not None:
                    joined = cur_groups - self.last_groups
                    left = self.last_groups - cur_groups

                    if joined:
                        details = get_group_details(joined)
                        lines = []
                        first_icon = None
                        for gid in joined:
                            info = details.get(gid, {})
                            gname = info.get("name", "?")
                            gicon = info.get("icon")
                            if gicon and not first_icon:
                                first_icon = gicon
                            lines.append(f"**{gname}** - `{gid}`")
                        send_discord(self.webhook_url, "Joined group [beta]",
                                     "\n".join(lines), color=0x2ecc71,
                                     image_url=first_icon, use_embed=self.use_embed, ping_text=self.ping_text)

                    if left:
                        send_discord(self.webhook_url, "Left group [beta]",
                                     "\n".join(f"`{gid}`" for gid in left),
                                     color=0x95a5a6, use_embed=self.use_embed, ping_text=self.ping_text)
                    self.last_groups = cur_groups

        print("[i] monitoring stopped")


def setup(conf):
    print("\n=== setup ===")
    print(f"target: {conf.get('target_id')}")
    print(f"webhook: {conf.get('webhook_url') or '(empty)'}")
    print(f"cookie: {'set' if conf.get('cookie') else '(empty)'}")
    print(f"interval: {conf.get('check_interval')}s")
    print(f"embed: {'yes' if conf.get('use_embed', True) else 'no'}")
    print("Enter - keep as is\n")

    v = input("Target (ID or username): ").strip()
    if v:
        if v.isdigit():
            conf["target_id"] = int(v)
        else:
            resolved_id = get_user_id_by_username(v)
            if resolved_id:
                conf["target_id"] = resolved_id
                print(f"  resolved '{v}' to ID {resolved_id}")
            else:
                print(f"  couldn't resolve '{v}', kept old ID")

    v = input("Webhook URL: ").strip()
    if v:
        if "discord.com/api/webhooks" in v:
            conf["webhook_url"] = v
        else:
            print("  doesn't look like a discord webhook, kept old")

    v = input("Cookie: ").strip()
    if v:
        conf["cookie"] = v

    v = input("Interval (min 30): ").strip()
    if v:
        try:
            conf["check_interval"] = max(30, int(v))
        except ValueError:
            print("  not a number, kept old")

    conf["use_embed"] = ask_yes_no("Send messages as embeds?",
                                   conf.get("use_embed", True))

    print("\n--- pings ---")
    conf["ping_everyone"] = ask_yes_no("Ping @everyone?", conf.get("ping_everyone", False))
    conf["ping_here"] = ask_yes_no("Ping @here?", conf.get("ping_here", False))
    
    v = input("Ping user IDs (space-separated, empty to keep current): ").strip()
    if v:
        if v.lower() in ("none", "clear", "0"):
            conf["ping_ids"] = []
            print("  cleared ping list")
        else:
            try:
                new_ids = [int(x) for x in v.split()]
                conf["ping_ids"] = new_ids
                print(f"  set {len(new_ids)} user IDs for pings")
            except ValueError:
                print("  error: please enter only numbers separated by spaces")

    save_conf(conf)
    print("[OK] saved to conf.json")
    return conf


def ask_yes_no(prompt, current):
    mark = "y" if current else "n"
    v = input(f"{prompt} [{mark}]: ").strip().lower()
    if not v:
        return current
    return v in ("y", "yes", "1", "true", "да")


def configure_tracking(conf):
    print("\n=== what to track ===")
    print("Enter - keep as is\n")

    conf["track_online"] = ask_yes_no("Notify when user comes online?",
                                      conf.get("track_online", True))
    conf["track_offline"] = ask_yes_no("Notify when user goes offline?",
                                       conf.get("track_offline", True))
    conf["track_friends"] = ask_yes_no("Track friends?",
                                       conf.get("track_friends", True))
    conf["track_followers"] = ask_yes_no("Track followers (who follows them)?",
                                         conf.get("track_followers", False))
    conf["track_followings"] = ask_yes_no("Track followings (who they follow)?",
                                          conf.get("track_followings", False))
    conf["track_avatar"] = ask_yes_no("Track avatar changes?",
                                      conf.get("track_avatar", True))

    print("\n[beta] groups use an unofficial endpoint, may break at any time.")
    conf["track_groups"] = ask_yes_no("Track groups? [beta]",
                                      conf.get("track_groups", False))

    save_conf(conf)
    print("[OK] saved to conf.json")
    return conf


def test_webhook(conf):
    target_id = conf.get("target_id")
    webhook_url = conf.get("webhook_url", "")

    if not target_id:
        print("[!] no target_id, run setup (option 3) first")
        return
    if not webhook_url or "discord.com/api/webhooks" not in webhook_url:
        print("[!] no valid webhook, run setup (option 3) first")
        return

    cookies = get_cookies(conf.get("cookie", ""))
    print("[i] gathering info...")

    info = get_user_info(cookies, target_id)
    presence_type, location = get_presence(cookies, target_id)
    friends = get_friends(cookies, target_id)
    followers = get_followers(cookies, target_id)
    followings = get_followings(cookies, target_id)
    avatar = get_avatar_url(cookies, target_id)

    status_map = {0: "offline", 1: "online", 2: f"playing: {location}", 3: "in studio"}
    status = status_map.get(presence_type, "?")
    friends_count = len(friends) if friends is not None else "hidden"
    followers_count = len(followers) if followers is not None else "hidden"
    followings_count = len(followings) if followings is not None else "hidden"

    flags = []
    if conf.get("track_online", True): flags.append("online")
    if conf.get("track_offline", True): flags.append("offline")
    if conf.get("track_friends", True): flags.append("friends")
    if conf.get("track_followers", False): flags.append("followers")
    if conf.get("track_followings", False): flags.append("followings")
    if conf.get("track_avatar", True): flags.append("avatar")
    if conf.get("track_groups", False): flags.append("groups[beta]")

    profile_url = f"https://www.roblox.com/users/{target_id}/profile"
    description = (
        f"**name:** [{info['name']}]({profile_url})\n"
        f"**display:** {info['display_name']}\n"
        f"**id:** `{target_id}`\n"
        f"**status:** {status}\n"
        f"**friends:** {friends_count}\n"
        f"**followers:** {followers_count}\n"
        f"**followings:** {followings_count}\n"
        f"**tracking:** {', '.join(flags) if flags else 'nothing'}\n"
        f"**cookie:** {'ok' if conf.get('cookie') else 'none'}\n"
        f"**interval:** {conf.get('check_interval')}s"
    )

    # Собираем пинг для теста
    pings = []
    if conf.get("ping_everyone"): pings.append("@everyone")
    if conf.get("ping_here"): pings.append("@here")
    for uid in conf.get("ping_ids", []):
        pings.append(f"<@{uid}>")
    ping_str = " ".join(pings)

    send_discord(webhook_url, "Tracker test", description,
                 color=0xf1c40f, image_url=avatar,
                 use_embed=conf.get("use_embed", True),
                 ping_text=ping_str)
    print("[OK] sent")


def wait_for_command(tracker):
    while not tracker.stop_flag:
        try:
            cmd = input().strip()
        except (EOFError, KeyboardInterrupt):
            tracker.stop()
            return
        if cmd == "0":
            print("[i] stopping...")
            tracker.stop()
            return
        elif cmd:
            print("  '0' - stop")


def start_monitoring(conf):
    if not conf.get("target_id"):
        print("[!] no target_id, run setup (option 3) first")
        return
    if not conf.get("webhook_url"):
        print("[!] no webhook, run setup (option 3) first")
        return
    if not (conf.get("track_online", True) or conf.get("track_offline", True)
            or conf.get("track_friends", True) or conf.get("track_avatar", True)
            or conf.get("track_groups", False) or conf.get("track_followers", False)
            or conf.get("track_followings", False)):
        print("[!] nothing to track, enable something in option 2")
        return

    if conf.get("track_groups"):
        print("[beta] groups tracker uses an unofficial endpoint and may break "
              "or hit rate limits. it won't crash the tracker, it'll just skip.")

    tracker = Tracker(conf)
    threading.Thread(target=wait_for_command, args=(tracker,), daemon=True).start()

    try:
        tracker.run()
    except KeyboardInterrupt:
        tracker.stop()
        print("\n[i] interrupted")

    time.sleep(0.3)


def main():
    conf = load_conf()
    while True:
        print("\n=== roblox tracker ===")
        print("1 - monitoring")
        print("2 - what to track")
        print("3 - setup (id / webhook / cookie / interval)")
        print("4 - webhook test")
        print("0 - exit")
        choice = input("> ").strip()

        if choice == "1":
            start_monitoring(conf)
            conf = load_conf()
        elif choice == "2":
            conf = configure_tracking(conf)
        elif choice == "3":
            conf = setup(conf)
        elif choice == "4":
            test_webhook(conf)
        elif choice == "0":
            break
        else:
            print("no such option")


if __name__ == "__main__":
    main()