import requests
from bs4 import BeautifulSoup
import csv
import argparse

import json

def scrape_mercadolivre(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Erro ao acessar a URL {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, 'html.parser')
    data = []

    preloaded_state_script = soup.find('script', {'id': '__PRELOADED_STATE__'})
    if not preloaded_state_script:
        # Fallback for pages that might not have the preloaded state
        products = soup.find_all('li', {'class': 'ui-search-layout__item'})
        for product in products:
            try:
                name = product.find('h2', {'class': 'ui-search-item__title'}).text

                price_symbol_element = product.find('span', {'class': 'andes-money-amount__currency-symbol'})
                price_symbol = price_symbol_element.text if price_symbol_element else 'R$'

                price_fraction = product.find('span', {'class': 'andes-money-amount__fraction'}).text

                price_cents_element = product.find('span', {'class': 'andes-money-amount__cents'})
                price_cents = price_cents_element.text if price_cents_element else '00'

                price = f'{price_symbol} {price_fraction},{price_cents}'

                product_url = product.find('a', {'class': 'ui-search-link'})['href']

                image_element = product.find('img', {'class': 'ui-search-result-image__image'})
                image_url = image_element['data-src'] if image_element and 'data-src' in image_element.attrs else (image_element['src'] if image_element else 'N/A')

                data.append([name, price, product_url, image_url])
            except (AttributeError, KeyError, TypeError) as e:
                # This will catch errors for sponsored items or items with different structures
                continue
        return data

    try:
        preloaded_state = json.loads(preloaded_state_script.string)
        results = preloaded_state.get('pageStoreState', {}).get('search', {}).get('results', [])

        for result in results:
            if result.get('id') == 'POLYCARD':
                try:
                    polycard = result.get('polycard', {})
                    metadata = polycard.get('metadata', {})
                    components = polycard.get('components', [])
                    pictures = polycard.get('pictures', {})

                    name_component = next((c for c in components if c.get('id') == 'title'), {})
                    name = name_component.get('title', {}).get('text', 'N/A')

                    price_component = next((c for c in components if c.get('id') == 'price'), {})
                    price_info = price_component.get('price', {})
                    current_price = price_info.get('current_price', {})
                    price_value = current_price.get('value', 'N/A')
                    price_currency = current_price.get('currency', 'BRL')
                    price = f"{price_currency} {price_value}"

                    product_url = metadata.get('url', 'N/A')
                    if product_url and not product_url.startswith('http'):
                        product_url = f"https://{metadata.get('site_domain', 'www.mercadolivre.com.br')}/{product_url}"

                    image_url = ''
                    if pictures and pictures.get('pictures'):
                        picture_id = pictures.get('pictures', [{}])[0].get('id')
                        if picture_id:
                            image_url = f"https://http2.mlstatic.com/D_NQ_NP_2X_{picture_id}-F.webp"

                    data.append([name, price, product_url, image_url])
                except Exception:
                    continue
    except (json.JSONDecodeError, KeyError):
        # Fallback to simple HTML parsing if JSON fails
        pass

    return data

def main():
    parser = argparse.ArgumentParser(description='Web Scraping no Mercado Livre.')
    parser.add_argument('--search', type=str, required=True, help='Termo de busca para o produto.')
    parser.add_argument('--pages', type=int, default=3, help='Número de páginas a serem raspadas.')
    args = parser.parse_args()

    search_term = args.search.replace(' ', '-')
    num_pages = args.pages

    filename = f'produtos_{search_term}.csv'

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Nome do Produto', 'Preço', 'URL do Produto', 'URL da Imagem'])

        for i in range(1, num_pages + 1):
            if i == 1:
                url = f'https://lista.mercadolivre.com.br/{search_term}'
            else:
                offset = (i - 1) * 50
                url = f'https://lista.mercadolivre.com.br/{search_term}_Desde_{offset+1}'

            data = scrape_mercadolivre(url)
            writer.writerows(data)

if __name__ == '__main__':
    main()
