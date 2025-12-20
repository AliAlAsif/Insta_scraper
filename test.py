import csv
import time
import random
import re
import json
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import subprocess
import sys

# ================= CONFIG =================
AUDIO_PAGE_URL = "https://www.instagram.com/reels/audio/1295310325396453/"
TARGET_COUNT = 100
CSV_FILE = "instagram_reels_with_metadata.csv"
CHROME_PROFILE_PATH = r"E:\chrome_instagram_profile"
DEBUG = False  # Set to True to see detailed logs


# ==========================================

def install_packages():
    """Install required packages"""
    try:
        import selenium
        print("✅ Selenium already installed")
    except ImportError:
        print("📦 Installing selenium...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "selenium"])


class InstagramReelsMetadataExtractor:
    def __init__(self):
        self.driver = None
        self.reels_data = []
        self.session_cookies = None

    def setup_chrome_driver(self):
        """Setup Chrome driver with Instagram settings"""
        print("🚀 Setting up Chrome driver...")

        chrome_options = Options()

        # Use existing Chrome profile
        if CHROME_PROFILE_PATH:
            chrome_options.add_argument(f"user-data-dir={CHROME_PROFILE_PATH}")
            chrome_options.add_argument("profile-directory=Default")

        # Instagram specific settings
        chrome_options.add_argument("--window-size=1200,900")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Add mobile user agent for better compatibility
        mobile_emulation = {
            "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1"
        }
        chrome_options.add_experimental_option("mobileEmulation", mobile_emulation)

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
        except Exception as e:
            print(f"❌ Chrome driver error: {e}")
            print("⚠️ Trying without mobile emulation...")
            chrome_options.add_experimental_option("mobileEmulation", {})
            self.driver = webdriver.Chrome(options=chrome_options)

        # Stealth modifications
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        print("✅ Chrome driver ready")
        return True

    def check_login_status(self):
        """Check if user is logged into Instagram"""
        print("\n" + "=" * 70)
        print("🔐 CHECKING LOGIN STATUS")
        print("=" * 70)

        try:
            # Go to Instagram and check for login indicators
            self.driver.get("https://www.instagram.com/")
            time.sleep(3)

            # Check for login form
            login_indicators = [
                "//input[@name='username']",
                "//input[@name='password']",
                "//button[contains(text(), 'Log in')]",
                "//button[contains(text(), 'Log In')]"
            ]

            for xpath in login_indicators:
                try:
                    elements = self.driver.find_elements(By.XPATH, xpath)
                    if elements:
                        print("❌ LOGIN REQUIRED - Please login manually")
                        print("\nSteps:")
                        print("1. Login form is visible in browser")
                        print("2. Enter your Instagram credentials")
                        print("3. Complete any security checks")
                        print("4. Wait for Instagram home to load")
                        print("5. Press ENTER here when done")

                        input("\n👉 Press ENTER after successful login...\n")

                        # Verify login by checking direct inbox
                        self.driver.get("https://www.instagram.com/direct/inbox/")
                        time.sleep(2)
                        return True
                except:
                    continue

            # Check if we see logged-in elements
            logged_in_indicators = [
                "//a[@href='/direct/inbox/']",
                "//a[contains(@href, '/explore/')]",
                "//nav",
                "//div[contains(@class, 'x1iyjqo2')]"
            ]

            for xpath in logged_in_indicators:
                try:
                    elements = self.driver.find_elements(By.XPATH, xpath)
                    if elements:
                        print("✅ Already logged in")
                        return True
                except:
                    continue

            print("⚠️ Could not verify login status, but continuing...")
            return True

        except Exception as e:
            print(f"⚠️ Login check error: {e}")
            return True

    def collect_reels_from_audio_page(self):
        """Collect all reel URLs from the audio page"""
        print(f"\n🎵 Loading audio page: {AUDIO_PAGE_URL}")
        self.driver.get(AUDIO_PAGE_URL)
        time.sleep(5)

        print("🔍 Collecting reel URLs from audio page...")

        all_urls = set()
        scroll_count = 0
        max_scrolls = 30

        # First, wait for any content to load
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "a"))
            )
        except:
            print("⚠️ Page taking time to load...")

        while scroll_count < max_scrolls and len(all_urls) < TARGET_COUNT:
            scroll_count += 1

            # Method 1: Find all reel links in page
            page_source = self.driver.page_source

            # Find reel URLs using regex
            reel_patterns = [
                r'https://www\.instagram\.com/reel/[A-Za-z0-9_-]+',
                r'"https://www\.instagram\.com/reel/[A-Za-z0-9_-]+"',
                r'/reel/[A-Za-z0-9_-]+',
                r'instagram\.com/reel/[A-Za-z0-9_-]+'
            ]

            for pattern in reel_patterns:
                matches = re.findall(pattern, page_source)
                for match in matches:
                    url = match.replace('"', '').replace("'", "")
                    if url.startswith('/'):
                        url = "https://www.instagram.com" + url
                    elif not url.startswith('http'):
                        url = "https://" + url

                    # Clean URL
                    if '?' in url:
                        url = url.split('?')[0]
                    if not url.endswith('/'):
                        url += '/'

                    if url.startswith('https://www.instagram.com/reel/'):
                        all_urls.add(url)

            # Method 2: Find anchor elements with /reel/ in href
            try:
                anchors = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/reel/']")
                for anchor in anchors:
                    try:
                        href = anchor.get_attribute("href")
                        if href and '/reel/' in href:
                            if '?' in href:
                                href = href.split('?')[0]
                            if not href.endswith('/'):
                                href += '/'
                            all_urls.add(href)
                    except:
                        continue
            except:
                pass

            print(f"🔄 Scroll {scroll_count}: Found {len(all_urls)} unique reels")

            # Scroll down
            if len(all_urls) < TARGET_COUNT:
                scroll_height = random.randint(800, 1200)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_height});")
                time.sleep(random.uniform(2, 3))
            else:
                break

        # Store collected URLs
        for url in list(all_urls)[:TARGET_COUNT]:
            self.reels_data.append({
                "url": url,
                "shortcode": url.split("/reel/")[1].rstrip("/"),
                "caption": "",
                "username": "",
                "profile_url": "",
                "timestamp": "",
                "likes": "",
                "comments": ""
            })

        print(f"\n✅ Collected {len(self.reels_data)} reel URLs")
        return len(self.reels_data)

    def extract_metadata_from_reel(self, reel_url, shortcode):
        """Extract metadata from a single reel using multiple methods"""
        metadata = {
            "caption": "",
            "username": "",
            "profile_url": "",
            "timestamp": "",
            "likes": "",
            "comments": ""
        }

        try:
            # Navigate to the reel
            self.driver.get(reel_url)
            time.sleep(3)  # Initial load

            # Wait for page to load
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "article"))
                )
            except:
                pass

            # Method 1: Try to extract from JSON-LD structured data
            try:
                script_elements = self.driver.find_elements(By.TAG_NAME, "script")
                for script in script_elements:
                    script_content = script.get_attribute("innerHTML")
                    if script_content and '"@type":"VideoObject"' in script_content:
                        # Parse JSON-LD
                        try:
                            start = script_content.find('{')
                            end = script_content.rfind('}') + 1
                            json_data = json.loads(script_content[start:end])

                            if "description" in json_data:
                                metadata["caption"] = json_data["description"]
                            if "author" in json_data:
                                metadata["username"] = json_data["author"]
                            if "uploadDate" in json_data:
                                metadata["timestamp"] = json_data["uploadDate"]
                        except:
                            pass
            except:
                pass

            # Method 2: Extract from meta tags
            if not metadata["caption"]:
                try:
                    meta_tags = self.driver.find_elements(By.TAG_NAME, "meta")
                    for tag in meta_tags:
                        property_attr = tag.get_attribute("property")
                        content_attr = tag.get_attribute("content")

                        if property_attr == "og:description" and content_attr:
                            metadata["caption"] = content_attr
                        elif property_attr == "og:title" and content_attr and not metadata["caption"]:
                            metadata["caption"] = content_attr
                except:
                    pass

            # Method 3: Try to find caption in page elements
            if not metadata["caption"]:
                caption_selectors = [
                    "//article//div[contains(@class, '_a9zs') or contains(@class, '_a9zr')]",
                    "//article//h1",
                    "//article//span[contains(text(), 'Caption')]/following-sibling::span",
                    "//div[contains(@role, 'dialog')]//div[contains(@class, 'x1lliihq')]",
                    "//div[@data-testid='post-comment-root']//span",
                    "//div[contains(@class, 'x1i10hfl')]/following-sibling::div//span"
                ]

                for xpath in caption_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        for element in elements:
                            text = element.text.strip()
                            if text and len(text) > 5 and len(text) < 500:
                                metadata["caption"] = text
                                break
                        if metadata["caption"]:
                            break
                    except:
                        continue

            # Method 4: Extract username from page
            if not metadata["username"]:
                username_selectors = [
                    "//header//a[contains(@href, '/')]",
                    "//a[contains(@href, '/') and not(contains(@href, '/reel/')) and not(contains(@href, '/p/'))]",
                    "//div[contains(@class, '_a9zr')]//a",
                    "//h2//a",
                    "//span[contains(@class, '_a9zr')]//a"
                ]

                for xpath in username_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        for element in elements:
                            href = element.get_attribute("href")
                            text = element.text.strip()
                            if href and "/p/" not in href and "/reel/" not in href:
                                if "instagram.com/" in href:
                                    username = href.split("instagram.com/")[1].split("/")[0]
                                    if username and len(username) > 1:
                                        metadata["username"] = username
                                        metadata["profile_url"] = f"https://www.instagram.com/{username}/"
                                        break
                            elif text and not text.startswith("http") and len(text) > 1:
                                metadata["username"] = text
                                metadata["profile_url"] = f"https://www.instagram.com/{text}/"
                                break
                        if metadata["username"]:
                            break
                    except:
                        continue

            # Method 5: Extract timestamp
            if not metadata["timestamp"]:
                time_selectors = [
                    "//time",
                    "//time[@datetime]",
                    "//a[contains(@href, 'taken_at')]",
                    "//span[contains(text(), 'ago')]",
                    "//div[contains(@class, '_a9zr')]//time"
                ]

                for xpath in time_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        for element in elements:
                            datetime_attr = element.get_attribute("datetime")
                            if datetime_attr:
                                try:
                                    dt = datetime.fromisoformat(datetime_attr.replace("Z", "+00:00"))
                                    metadata["timestamp"] = dt.strftime("%Y-%m-%d %H:%M:%S")
                                    break
                                except:
                                    pass
                            else:
                                text = element.text.strip()
                                if text and ("ago" in text.lower() or "hour" in text.lower() or "day" in text.lower()):
                                    metadata["timestamp"] = text
                                    break
                        if metadata["timestamp"]:
                            break
                    except:
                        continue

            # Method 6: Try to get likes and comments
            try:
                # Look for like count
                like_selectors = [
                    "//span[contains(text(), 'likes')]/preceding-sibling::span",
                    "//button[contains(@aria-label, 'like')]/span",
                    "//div[contains(@class, '_aacl')]/span"
                ]

                for xpath in like_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        if elements:
                            text = elements[0].text.strip()
                            if text and text.isdigit() or "K" in text or "M" in text:
                                metadata["likes"] = text
                                break
                    except:
                        continue

                # Look for comment count
                comment_selectors = [
                    "//span[contains(text(), 'comments')]/preceding-sibling::span",
                    "//button[contains(@aria-label, 'comment')]/span"
                ]

                for xpath in comment_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        if elements:
                            text = elements[0].text.strip()
                            if text and text.isdigit() or "K" in text or "M" in text:
                                metadata["comments"] = text
                                break
                    except:
                        continue

            except:
                pass

            # Clean up caption
            if metadata["caption"]:
                # Remove common Instagram text
                metadata["caption"] = re.sub(r'\s*•\s*Follow\s*', '', metadata["caption"])
                metadata["caption"] = re.sub(r'\s*…\s*more\s*', '', metadata["caption"])
                metadata["caption"] = metadata["caption"].strip()

            return metadata

        except Exception as e:
            if DEBUG:
                print(f"❌ Error extracting metadata: {e}")
            return metadata

    def extract_all_metadata(self):
        """Extract metadata for all collected reels"""
        if not self.reels_data:
            print("❌ No reels to process")
            return 0

        print(f"\n🔍 Extracting metadata for {len(self.reels_data)} reels...")
        print("This may take several minutes. Please wait...")

        successful = 0

        for index, reel in enumerate(self.reels_data, 1):
            try:
                print(f"\n📝 Processing {index}/{len(self.reels_data)}: {reel['shortcode']}")

                metadata = self.extract_metadata_from_reel(reel["url"], reel["shortcode"])

                # Update reel data
                reel["caption"] = metadata["caption"] if metadata["caption"] else "No caption"
                reel["username"] = metadata["username"] if metadata["username"] else "Unknown"
                reel["profile_url"] = metadata["profile_url"] if metadata["profile_url"] else "Profile not found"
                reel["timestamp"] = metadata["timestamp"] if metadata["timestamp"] else "Date not found"
                reel["likes"] = metadata["likes"] if metadata["likes"] else "N/A"
                reel["comments"] = metadata["comments"] if metadata["comments"] else "N/A"

                # Show progress
                if metadata["caption"] and metadata["caption"] != "No caption":
                    preview = metadata["caption"][:80] + "..." if len(metadata["caption"]) > 80 else metadata["caption"]
                    print(f"   ✅ Caption: {preview}")
                if metadata["username"] and metadata["username"] != "Unknown":
                    print(f"   👤 User: {metadata['username']}")

                successful += 1

                # Add delay to avoid rate limiting
                if index < len(self.reels_data):
                    delay = random.uniform(2, 4)
                    time.sleep(delay)

            except Exception as e:
                print(f"   ❌ Failed to process: {str(e)[:50]}")
                continue

        print(f"\n✅ Successfully extracted metadata for {successful}/{len(self.reels_data)} reels")
        return successful

    def save_to_csv(self, detailed=True):
        """Save results to CSV file"""
        if not self.reels_data:
            print("❌ No data to save")
            return False

        try:
            # Backup existing file
            if Path(CSV_FILE).exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup = f"{Path(CSV_FILE).stem}_backup_{timestamp}.csv"
                Path(CSV_FILE).rename(backup)
                print(f"📂 Created backup: {backup}")

            if detailed:
                # Save detailed CSV with all metadata
                with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)

                    # Write detailed header
                    writer.writerow(["reel_url", "caption", "username", "profile_url", "timestamp", "likes", "comments",
                                     "shortcode"])

                    for reel in self.reels_data:
                        writer.writerow([
                            reel["url"],
                            reel["caption"],
                            reel["username"],
                            reel["profile_url"],
                            reel["timestamp"],
                            reel["likes"],
                            reel["comments"],
                            reel["shortcode"]
                        ])

                print(f"💾 Saved detailed data for {len(self.reels_data)} reels to {CSV_FILE}")

                # Show preview
                print("\n📋 DETAILED CSV PREVIEW (first 3 reels):")
                print("=" * 100)
                for i, reel in enumerate(self.reels_data[:3], 1):
                    print(f"\nReel {i}:")
                    print(f"  URL: {reel['url']}")
                    print(f"  Caption: {reel['caption'][:100]}..." if len(
                        reel['caption']) > 100 else f"  Caption: {reel['caption']}")
                    if reel['username'] != "Unknown":
                        print(f"  User: {reel['username']}")
                    if reel['timestamp'] != "Date not found":
                        print(f"  Posted: {reel['timestamp']}")
                    print("-" * 50)

            else:
                # Save simple format (original format)
                with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["reel_url", "reel_details"])

                    for reel in self.reels_data:
                        details = f"Caption: {reel['caption']} | Profile: {reel['profile_url']} | Created: {reel['timestamp']}"
                        writer.writerow([reel["url"], details])

                print(f"💾 Saved simple data for {len(self.reels_data)} reels to {CSV_FILE}")

            return True

        except Exception as e:
            print(f"❌ Error saving CSV: {e}")
            return False

    def analyze_results(self):
        """Analyze and display statistics about collected data"""
        if not self.reels_data:
            return

        print("\n" + "=" * 80)
        print("📊 DATA ANALYSIS")
        print("=" * 80)

        total = len(self.reels_data)

        # Count metrics
        captions_found = sum(1 for r in self.reels_data if r["caption"] and r["caption"] not in ["No caption", ""])
        usernames_found = sum(1 for r in self.reels_data if r["username"] and r["username"] != "Unknown")
        timestamps_found = sum(1 for r in self.reels_data if r["timestamp"] and r["timestamp"] != "Date not found")
        profiles_found = sum(1 for r in self.reels_data if r["profile_url"] and r["profile_url"] != "Profile not found")

        print(f"✅ Total Reels Collected: {total}")
        print(f"✅ Reels with Captions: {captions_found}/{total} ({captions_found / total * 100:.1f}%)")
        print(f"✅ Reels with Usernames: {usernames_found}/{total} ({usernames_found / total * 100:.1f}%)")
        print(f"✅ Reels with Timestamps: {timestamps_found}/{total} ({timestamps_found / total * 100:.1f}%)")
        print(f"✅ Reels with Profile URLs: {profiles_found}/{total} ({profiles_found / total * 100:.1f}%)")

        # Show sample of successful extractions
        print("\n📋 SUCCESSFUL EXTRACTIONS (first 5):")
        print("-" * 80)

        successful = [r for r in self.reels_data if r["caption"] != "No caption" and r["username"] != "Unknown"]

        for i, reel in enumerate(successful[:5], 1):
            print(f"\n{i}. {reel['shortcode']}")
            print(f"   User: {reel['username']}")
            print(f"   Caption: {reel['caption'][:80]}..." if len(
                reel['caption']) > 80 else f"   Caption: {reel['caption']}")
            if reel['timestamp'] != "Date not found":
                print(f"   Posted: {reel['timestamp']}")

        # Show failed extractions
        failed = [r for r in self.reels_data if r["caption"] == "No caption" or r["username"] == "Unknown"]
        if failed:
            print(f"\n⚠️  Failed to extract metadata for {len(failed)} reels")
            if len(failed) <= 10:
                print("   Failed reels:", ", ".join([r['shortcode'] for r in failed[:10]]))

        print(f"\n📁 Complete data saved to: {CSV_FILE}")

    def cleanup(self):
        """Cleanup resources"""
        if self.driver:
            print("\n🛑 Closing browser...")
            self.driver.quit()


# ================= MAIN =================
def main():
    print("\n" + "=" * 80)
    print("🎵 INSTAGRAM REELS METADATA EXTRACTOR - COMPLETE")
    print("=" * 80)
    print("Collects reels using specific audio with FULL metadata extraction")
    print("=" * 80)

    # Install dependencies
    install_packages()

    # Create scraper instance
    scraper = InstagramReelsMetadataExtractor()

    try:
        # Step 1: Setup Chrome
        print("\n📱 STEP 1: SETTING UP CHROME DRIVER")
        print("-" * 40)
        if not scraper.setup_chrome_driver():
            return

        # Step 2: Check login
        print("\n🔐 STEP 2: VERIFYING LOGIN STATUS")
        print("-" * 40)
        scraper.check_login_status()

        # Step 3: Collect reel URLs
        print("\n🔗 STEP 3: COLLECTING REEL URLs")
        print("-" * 40)
        url_count = scraper.collect_reels_from_audio_page()

        if url_count == 0:
            print("\n❌ No reels found!")
            print("Possible reasons:")
            print("  1. Not logged into Instagram")
            print("  2. Audio page doesn't exist")
            print("  3. No reels use this audio")
            print("  4. Try manually visiting the URL in your browser")
            scraper.cleanup()
            return

        # Step 4: Extract metadata
        print("\n🔍 STEP 4: EXTRACTING METADATA")
        print("-" * 40)
        metadata_count = scraper.extract_all_metadata()

        # Step 5: Save results
        print("\n💾 STEP 5: SAVING RESULTS")
        print("-" * 40)
        scraper.save_to_csv(detailed=True)

        # Step 6: Show analysis
        scraper.analyze_results()

        print("\n" + "=" * 80)
        print("🎉 PROCESS COMPLETED SUCCESSFULLY!")
        print("=" * 80)
        print("\n📋 SUMMARY:")
        print(f"   - Collected {url_count} reel URLs")
        print(f"   - Extracted metadata for {metadata_count} reels")
        print(f"   - Saved to: {CSV_FILE}")
        print("\n📁 The CSV file contains:")
        print("   ✅ Full reel URLs")
        print("   ✅ Captions (when available)")
        print("   ✅ Usernames")
        print("   ✅ Profile URLs")
        print("   ✅ Timestamps")
        print("   ✅ Like counts")
        print("   ✅ Comment counts")

    except KeyboardInterrupt:
        print("\n\n⚠️ Script interrupted by user")
        if scraper.reels_data:
            print("\n💾 Saving collected data before exit...")
            scraper.save_to_csv(detailed=True)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        scraper.cleanup()
        print("\n" + "=" * 80)
        print("✅ Script finished")
        print("=" * 80)


if __name__ == "__main__":
    main()