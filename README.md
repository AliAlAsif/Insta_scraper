
---

## 📄 Project Description(Use test.py)

This project is a **Python-based Instagram scraper** designed to collect **Reels metadata associated with a specific audio track**.
Using **Selenium with an authenticated Chrome profile**, the script navigates Instagram’s audio page, dynamically discovers Reel URLs, and reliably extracts detailed metadata directly from Instagram’s **embedded GraphQL JSON data**.

Unlike traditional scrapers that rely on unstable CSS selectors, this implementation parses Instagram’s internal data structures to retrieve **captions, creator profile URLs, and creation timestamps**, making it significantly more robust against UI and class-name changes.

The collected data is exported into a **CSV file** in a clean, structured format, suitable for data analysis, research, or content trend studies.

---

## 🔑 Key Features

* Collects Reels using a **specific Instagram audio**
* Uses an **already logged-in Chrome profile** (no hardcoded credentials)
* Extracts:

  * Reel caption (description)
  * Creator profile URL
  * Reel creation date & time
* Parses **GraphQL JSON** instead of fragile HTML selectors
* Automatically scrolls to load additional Reels
* Saves results in a **CSV file**
* Designed for **stability and future compatibility**

---

## 🛠️ Technologies Used

* **Python 3**
* **Selenium WebDriver**
* **Google Chrome**
* **Regular Expressions (Regex)**
* **Instagram GraphQL data parsing**
* **CSV data handling**

---

## ⚠️ Notes & Limitations

* Requires a **valid Instagram login session**
* Headless mode is not recommended
* Subject to Instagram’s rate limits and usage policies
* Intended for **educational and research purposes**

---





