import csv
import time
import random
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By


# ================= CONFIG =================
AUDIO_PAGE_URL = "https://www.instagram.com/reels/audio/1295310325396453/"
TARGET_COUNT = 50
CSV_FILE = "instagram_audio_reels_detailed.csv"
CHROME_PROFILE_PATH = r"E:\chrome_instagram_profile"
# =========================================


class InstagramAudioReelsScraper:

    def __init__(self):
        self.driver = None
        self.reels = []

    # ---------------- DRIVER ----------------
    def setup_driver(self):
        print("🚀 Launching Chrome...")

        options = Options()
        options.add_argument(f"user-data-dir={CHROME_PROFILE_PATH}")
        options.add_argument("--window-size=1400,1000")
        options.add_argument("--disable-blink-features=AutomationControlled")

        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        print("✅ Chrome ready")

    # ---------------- LOGIN ----------------
    def ensure_login(self):
        self.driver.get("https://www.instagram.com/")
        time.sleep(5)

        if self.driver.find_elements(By.NAME, "username"):
            print("🔐 Login required.")
            print("➡️ Please login manually in the opened browser.")
            input("👉 Press ENTER after login...")

        print("✅ Logged in")

    # ---------------- COLLECT REEL URLS ----------------
    def collect_reel_urls(self):
        print("\n🎵 Loading audio page...")
        self.driver.get(AUDIO_PAGE_URL)
        time.sleep(6)

        urls = set()
        scrolls = 0

        while len(urls) < TARGET_COUNT and scrolls < 30:
            scrolls += 1

            anchors = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/reel/']")
            for a in anchors:
                href = a.get_attribute("href")
                if href:
                    href = href.split("?")[0]
                    if not href.endswith("/"):
                        href += "/"
                    urls.add(href)

            print(f"🔄 Scroll {scrolls}: {len(urls)} reels")

            self.driver.execute_script("window.scrollBy(0, 1500);")
            time.sleep(random.uniform(2.5, 3.5))

        self.reels = [{"url": u} for u in list(urls)[:TARGET_COUNT]]
        print(f"✅ Collected {len(self.reels)} reel URLs")

    # ---------------- JS DATA EXTRACTION ----------------
    def extract_reel_details_js(self):
        """
        Extract reel metadata from JavaScript runtime memory
        """
        try:
            data = self.driver.execute_script("""
                return window.__INITIAL_STATE__ || window._sharedData || null;
            """)

            if not data:
                return None, None, None

            def find_media(obj):
                if isinstance(obj, dict):
                    if "shortcode_media" in obj:
                        return obj["shortcode_media"]
                    for v in obj.values():
                        res = find_media(v)
                        if res:
                            return res
                elif isinstance(obj, list):
                    for i in obj:
                        res = find_media(i)
                        if res:
                            return res
                return None

            media = find_media(data)
            if not media:
                return None, None, None

            # Caption
            caption = ""
            edges = media.get("edge_media_to_caption", {}).get("edges", [])
            if edges:
                caption = edges[0]["node"]["text"]

            # Profile
            username = media["owner"]["username"]
            profile_url = f"https://www.instagram.com/{username}/"

            # Date
            ts = media.get("taken_at_timestamp")
            created_at = (
                datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
                if ts else None
            )

            return caption, profile_url, created_at

        except Exception:
            return None, None, None

    # ---------------- EXTRACT ALL DETAILS ----------------
    def extract_all_details(self):
        print("\n🔍 Extracting reel metadata...")

        for i, reel in enumerate(self.reels, 1):
            print(f"📝 {i}/{len(self.reels)} → {reel['url']}")

            self.driver.get(reel["url"])
            time.sleep(6)  # IMPORTANT: allow JS to hydrate

            caption, profile, created = self.extract_reel_details_js()

            reel["caption"] = caption or "[No caption found]"
            reel["profile"] = profile or "[Profile not found]"
            reel["created"] = created or "[Date not found]"

            time.sleep(random.uniform(1.5, 2.5))

        print("✅ Metadata extraction completed")

    # ---------------- SAVE CSV ----------------
    def save_csv(self):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["reel_url", "reel_details"])

            for r in self.reels:
                details = (
                    f"Caption: {r['caption']} | "
                    f"Profile: {r['profile']} | "
                    f"Created: {r['created']}"
                )
                writer.writerow([r["url"], details])

        print(f"\n💾 Saved → {CSV_FILE}")

    # ---------------- CLEANUP ----------------
    def close(self):
        if self.driver:
            self.driver.quit()


# ================= MAIN =================
def main():
    print("=" * 80)
    print("🎵 INSTAGRAM AUDIO REELS SCRAPER (FULL FIX)")
    print("=" * 80)

    scraper = InstagramAudioReelsScraper()

    try:
        scraper.setup_driver()
        scraper.ensure_login()
        scraper.collect_reel_urls()
        scraper.extract_all_details()
        scraper.save_csv()

        total = len(scraper.reels)
        captions = sum(1 for r in scraper.reels if r["caption"] != "[No caption found]")
        profiles = sum(1 for r in scraper.reels if r["profile"] != "[Profile not found]")
        dates = sum(1 for r in scraper.reels if r["created"] != "[Date not found]")

        print("\n📊 SUMMARY")
        print(f"Total reels: {total}")
        print(f"Captions found: {captions}")
        print(f"Profiles found: {profiles}")
        print(f"Dates found: {dates}")

    finally:
        scraper.close()
        print("\n✅ Done")


if __name__ == "__main__":
    main()
