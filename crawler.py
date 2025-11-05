import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from nltk.stem import PorterStemmer
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter, defaultdict
import time
import re
import datetime
import json
import os

# ----------------------------
# CONFIGURATION
# ----------------------------
stemmer = PorterStemmer()
STOP_WORDS = set(stopwords.words('english'))
MAX_URLS = 500
CRAWL_DELAY = 1  # seconds between requests
OUTPUT_INDEX = "web_index.json"

# ----------------------------
# TEXT CLEANING FUNCTIONS
# ----------------------------
def clean_text(html):
    """Remove HTML tags and return clean text."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator=' ')
    text = re.sub(r'\s+', ' ', text)  # normalize whitespace
    return text.strip()

def tokenize_and_stem(text):
    """Tokenize text and return stemmed words."""
    tokens = word_tokenize(text.lower())
    words = [stemmer.stem(word) for word in tokens if word.isalpha()]
    return words

# ----------------------------
# MAIN CRAWLER FUNCTION
# ----------------------------
def crawl(seed_url):
    """Crawl up to MAX_URLS pages starting from seed_url."""
    visited = set()
    frontier = [seed_url]
    word_counter = Counter()
    stopword_count = 0
    inverted_index = defaultdict(list)

    while frontier and len(visited) < MAX_URLS:
        url = frontier.pop(0)
        if url in visited:
            continue

        try:
            response = requests.get(url, timeout=5)
            if 'text/html' not in response.headers.get('Content-Type', ''):
                continue
            html = response.text
        except requests.RequestException:
            continue

        visited.add(url)
        print(f"[{len(visited)}] Crawling: {url}")

        # Extract and clean text
        text = clean_text(html)
        words = tokenize_and_stem(text)
        stopword_count += sum(1 for w in words if w in STOP_WORDS)
        word_counter.update(words)

        # Update inverted index
        unique_terms = set(words)
        for term in unique_terms:
            inverted_index[term].append(url)

        # Extract new links
        soup = BeautifulSoup(html, "html.parser")
        for link in soup.find_all('a', href=True):
            new_url = urljoin(url, link['href'])
            parsed = urlparse(new_url)
            if parsed.scheme in ('http', 'https'):
                new_url = parsed.geturl()
                if new_url not in visited and new_url not in frontier:
                    frontier.append(new_url)

        time.sleep(CRAWL_DELAY)

    return visited, word_counter, stopword_count, inverted_index

# ----------------------------
# MAIN EXECUTION BLOCK
# ----------------------------
def main():
    seed_url = input("Enter seed URL (e.g. https://example.com): ").strip()
    start_time = datetime.datetime.now().strftime("%H:%M")

    visited, word_counter, stopword_count, inverted_index = crawl(seed_url)

    end_time = datetime.datetime.now().strftime("%H:%M")

    # ----------------------------
    # SAVE INDEX FILE
    # ----------------------------
    index_data = {
        "documents": list(visited),
        "tokens": sum(word_counter.values()),
        "unique_terms": len(word_counter),
        "stop_words": stopword_count,
        "inverted_index": inverted_index
    }

    with open(OUTPUT_INDEX, "w", encoding="utf-8") as f:
        json.dump(index_data, f, indent=2)

    # ----------------------------
    # FINAL SUMMARY (Unit 4 Format)
    # ----------------------------
    print(f"\nStart Time: {start_time}")
    print("Crawling Complete")
    print(f"Documents {len(visited)}")
    print(f"Tokens {sum(word_counter.values())}")
    print(f"Unique Terms {len(word_counter)}")
    print(f"Stop Words {stopword_count}")
    print(f"End Time: {end_time}")
    print(f"\nIndex saved to: {os.path.abspath(OUTPUT_INDEX)}")

# ----------------------------
# ENTRY POINT
# ----------------------------
if __name__ == "__main__":
    main()
