"""Запасная копия каталога для покупателей, у которых облако (Supabase) недоступно.
Забирает витрину магазинов и миниатюры фото и кладёт их в папку data/ этого сайта.
Запускается роботом GitHub по расписанию (.github/workflows/catalog.yml)."""
import json, os, re, urllib.request

API = 'https://jkeiiggjwweezmjmjfmo.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImprZWlpZ2dqd3dlZXptam1qZm1vIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTQyMzIwNzksImV4cCI6MjEwOTgwODA3OX0.zQtX4UN8tyf2dyt9Og0BakVK2EDnEtpws6ygSyFiF0Y'
SHOPS = ['ksusha', 'test']
PATH_RE = re.compile(r'^org/[0-9a-f-]{36}/[0-9a-f]{16}/[0-9a-f]{16}_t\.jpg$')


def catalog(slug):
    req = urllib.request.Request(f'{API}/rest/v1/rpc/shop_catalog', data=json.dumps({'p_slug': slug}).encode(),
                                 headers={'apikey': KEY, 'Authorization': f'Bearer {KEY}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b'null')


def main():
    os.makedirs('data/ph', exist_ok=True)
    need = set()
    for slug in SHOPS:
        cat = catalog(slug)
        with open(f'data/catalog_{slug}.json', 'w', encoding='utf-8') as f:
            json.dump(cat, f, ensure_ascii=False, separators=(',', ':'))
        for m in (cat or {}).get('models', []):
            for c in m.get('colors', []):
                if c.get('thumb') and PATH_RE.match(c['thumb']):
                    need.add(c['thumb'])
    for p in sorted(need):
        dst = os.path.join('data/ph', p)
        if os.path.exists(dst):
            continue  # имя файла = отпечаток содержимого, повторно качать не нужно
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with urllib.request.urlopen(f'{API}/storage/v1/object/public/product-photos/{p}', timeout=30) as r:
            b = r.read()
        if b[:2] == b'\xff\xd8':
            with open(dst, 'wb') as f:
                f.write(b)
    # Миниатюры товаров, которых больше нет на сайте, убираем
    for root, _, files in os.walk('data/ph'):
        for fn in files:
            rel = os.path.relpath(os.path.join(root, fn), 'data/ph').replace(os.sep, '/')
            if rel not in need:
                os.remove(os.path.join(root, fn))
    print(f'каталогов: {len(SHOPS)}, миниатюр: {len(need)}')


if __name__ == '__main__':
    main()
