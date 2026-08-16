import argparse
import csv
from urllib.parse import urlencode, urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://mdcomputers.in/"


def scrape_products(search_term):
    params = {
        "route": "product/search",
        "search": search_term,
    }

    url = BASE_URL + "?" + urlencode(params)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/151.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    print(f"Searching MDComputers for: {search_term}")

    response = requests.get(url, headers=headers, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    products = []

    # Try the common product-card structures used by the site.
    product_cards = soup.select(
        ".product-layout, "
        ".product-grid-item, "
        ".product-thumb, "
        ".product-item"
    )

    # Remove duplicates caused by overlapping selectors
    unique_cards = []
    seen_cards = set()

    for card in product_cards:
        card_text = card.get_text(" ", strip=True)

        if card_text not in seen_cards:
            seen_cards.add(card_text)
            unique_cards.append(card)

    product_cards = unique_cards

    for card in product_cards:

        # Product name
        name_tag = (
            card.select_one(".name a")
            or card.select_one(".product-name a")
            or card.select_one("h4 a")
            or card.select_one("h3 a")
            or card.select_one("h2 a")
        )

        if not name_tag:
            continue

        name = name_tag.get_text(" ", strip=True)

        # Product URL
        product_url = name_tag.get("href", "")
        product_url = urljoin(BASE_URL, product_url)

        # Price
        price_new = (
            card.select_one(".price-new")
            or card.select_one(".special-price")
            or card.select_one(".price")
        )

        price = price_new.get_text(" ", strip=True) if price_new else ""

        # Original price
        price_old = card.select_one(".price-old")

        original_price = (
            price_old.get_text(" ", strip=True)
            if price_old
            else ""
        )

        # Image
        image_tag = card.select_one("img")

        image_url = ""

        if image_tag:
            image_url = (
                image_tag.get("data-src")
                or image_tag.get("data-original")
                or image_tag.get("src")
                or ""
            )

            image_url = urljoin(BASE_URL, image_url)

        products.append({
            "name": name,
            "price": price,
            "original_price": original_price,
            "product_url": product_url,
            "image_url": image_url,
        })

    return products


def save_to_csv(products, filename="products.csv"):

    if not products:
        print("No products found.")
        return

    fields = [
        "name",
        "price",
        "original_price",
        "product_url",
        "image_url",
    ]

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(products)

    print(f"\nSaved {len(products)} products to {filename}")


def main():

    parser = argparse.ArgumentParser(
        description="Scrape product details from MDComputers"
    )

    parser.add_argument(
        "search",
        help='Search term, e.g. "external hard drive"'
    )

    args = parser.parse_args()

    try:

        products = scrape_products(args.search)

        print(f"Found {len(products)} products.")

        if products:

            print("\nProducts:\n")

            for index, product in enumerate(products, start=1):

                print(f"{index}. {product['name']}")
                print(f"   Price: {product['price']}")

                if product["original_price"]:
                    print(
                        f"   Original Price: "
                        f"{product['original_price']}"
                    )

                print(f"   URL: {product['product_url']}")
                print()

            save_to_csv(products)

    except requests.RequestException as error:

        print(f"Request failed: {error}")

    except Exception as error:

        print(f"Error: {error}")


if __name__ == "__main__":
    main()