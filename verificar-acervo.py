"""Verifica fontes pelo YouTube Data API v3; nao baixa nem contorna bloqueios."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
ID = re.compile(r'^[A-Za-z0-9_-]{11}$')

def api(endpoint, params, key):
    url = 'https://www.googleapis.com/youtube/v3/' + endpoint + '?' + urlencode({**params, 'key': key})
    with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=30) as res:
        return json.load(res)

def ids_for(catalog):
    return list(dict.fromkeys(x for v in catalog for x in [v.get('id'), *(v.get('alternatives') or [])] if isinstance(x, str) and ID.fullmatch(x)))

def verify(ids, key, region='BR'):
    results = {}
    for i in range(0, len(ids), 50):
        batch = ids[i:i+50]
        data = api('videos', {'part':'status,contentDetails', 'id':','.join(batch)}, key)
        found = {v['id']:v for v in data['items']}
        for id_ in batch:
            if id_ not in found:
                results[id_] = 'missing'
                continue
            v = found[id_]
            restrictions = v.get('contentDetails', {}).get('regionRestriction', {})
            restricted = region in restrictions.get('blocked', []) or ('allowed' in restrictions and region not in restrictions['allowed'])
            results[id_] = 'embeddable' if v.get('status', {}).get('embeddable') is True and not restricted else 'blocked'
    return results

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalogo', type=Path, default=ROOT/'site/catalogo.json')
    p.add_argument('--buscar', help='Pesquisa candidatos incorporaveis; revise antes de cadastrar')
    p.add_argument('--limite', type=int, default=15, choices=range(1,51), metavar='1-50')
    args = p.parse_args()
    key = os.getenv('YOUTUBE_API_KEY', '').strip()
    if not key:
        p.error('Defina YOUTUBE_API_KEY no terminal (YouTube Data API v3).')
    try:
        if args.buscar:
            result = api('search', {'part':'snippet','type':'video','q':args.buscar,'videoEmbeddable':'true','videoSyndicated':'true','regionCode':'BR','relevanceLanguage':'pt','maxResults':args.limite},key)
            for item in result['items']:
                s = item['snippet']; video = item['id']['videoId']
                print(f"{s['title']} | {s['channelTitle']} | https://www.youtube.com/watch?v={video}")
            print('Revise episodio, idioma e autorizacao antes de associar. A pesquisa nao altera o catalogo.')
            return 0
        catalog = json.loads(args.catalogo.read_text(encoding='utf-8-sig'))
        if not isinstance(catalog, list): raise ValueError('Catalogo deve ser uma lista JSON')
        results = verify(ids_for(catalog), key)
        report = {'version':1, 'checkedAt':dt.datetime.now(dt.timezone.utc).isoformat(), 'videos':results}
        out = ROOT/'site/disponibilidade.json'; tmp = out.with_suffix('.tmp')
        tmp.write_text(json.dumps(report, indent=2), encoding='utf-8'); tmp.replace(out)
        for v in catalog:
            print(f"{v['title']} | " + ', '.join(f'{id_}: {results.get(id_, "unknown")}' for id_ in ids_for([v])))
        print('Resultado: ' + ', '.join(f'{state}={list(results.values()).count(state)}' for state in ('embeddable','blocked','missing')))
        print('Relatorio salvo em site/disponibilidade.json; nao garante reproducao. Recarregue a TV.')
        return 0
    except HTTPError as e:
        print(f'API retornou HTTP {e.code}. Verifique a chave, ativacao da API e quota. Relatorio anterior preservado.',file=sys.stderr)
    except (URLError, TimeoutError):
        print('Falha de conexao com a API. Relatorio anterior preservado.',file=sys.stderr)
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(f'Falha ao processar: {type(e).__name__}.',file=sys.stderr)
    return 1

if __name__ == '__main__':
    sys.exit(main())
