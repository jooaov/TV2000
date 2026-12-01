"""Terminal-only authorized offline downloads. Default action is a dry-run plan."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from midia_local import MEDIA, ROOT, ID, media_path


def cap(v):
    return 360 if v['era'] == 1990 or v.get('category') == 'ads' else 480


def selection(videos, era=None, ids=None, ads=False, channel=None):
    if not isinstance(videos, list):
        raise ValueError('O catalogo deve ser uma lista JSON.')
    unique = {}
    for v in videos:
        if not isinstance(v, dict) or not isinstance(v.get('id'), str) or not ID.fullmatch(v['id']) or v.get('era') not in (1990, 2000):
            raise ValueError('Registro invalido no catalogo (ID ou decada).')
        if (era and era != v['era']) or (ids and v['id'] not in ids) or (ads and v.get('category') != 'ads') or (channel and v.get('channel', '').lower() != channel.lower()):
            continue
        if v['id'] not in unique or cap(v) < cap(unique[v['id']]):
            unique[v['id']] = v
    if ids and set(ids) - unique.keys():
        raise ValueError('IDs ausentes nos filtros: ' + ', '.join(sorted(set(ids) - unique.keys())))
    return list(unique.values())


# Planning only: total bitrates (video + audio) in decimal Mbit/s.
# Actual download sizes depend on formats offered by each authorized source.
BITRATES = {360: (0.5, 0.7, 0.9), 480: (0.8, 1.1, 1.5)}


def estimate(videos):
    seconds = 0
    totals = [0.0, 0.0, 0.0]
    unknown = 0
    for v in videos:
        duration = v.get('duration')
        if not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
            unknown += 1
            continue
        seconds += duration
        for i, rate in enumerate(BITRATES[cap(v)]):
            totals[i] += duration * rate / 8000  # decimal GB
    return seconds, totals, unknown


def print_estimate(videos):
    duration, (low, mid, high), unknown = estimate(videos)
    print(f'\nDuracao cadastrada: {int(duration)//3600}h {(int(duration)%3600)//60:02d}min')
    print(f'Estimativa: {low:.2f} a {high:.2f} GB; valor central {mid:.2f} GB.')
    print('Estimativa baseada na duracao do catalogo e em bitrates hipoteticos, nao no tamanho real do YouTube.')
    if unknown:
        print(f'{unknown} video(s) sem duracao valida nao foram incluidos no calculo.')


def command(v, staging, runtime):
    height = cap(v)
    fmt = (f'bv[height<={height}][vcodec^=avc1][ext=mp4]+ba[ext=m4a][acodec^=mp4a]'
           f'/b[height<={height}][ext=mp4][vcodec^=avc1][acodec^=mp4a]')
    return [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-plugin-dirs',
            '--no-playlist', '--no-overwrites', '--continue', '--retries', '3',
            '--fragment-retries', '3', '--socket-timeout', '30', '--no-mtime',
            '--no-js-runtimes', '--js-runtimes', runtime, '--match-filter', '!is_live & !is_upcoming',
            '--format', fmt, '--merge-output-format', 'mp4',
            '--output', str(staging / (v['id'] + '.%(ext)s')),
            'https://www.youtube.com/watch?v=' + v['id']]


def probe(file, height):
    proc = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(file)],
                          check=True, capture_output=True, text=True, timeout=60)
    info = json.loads(proc.stdout)
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in info['streams'] if s['codec_type'] == 'audio')
    duration = float(info['format']['duration'])
    if not math.isfinite(duration) or duration <= 0 or video['codec_name'] != 'h264' or audio['codec_name'] != 'aac' or not 0 < video['height'] <= height:
        raise ValueError('MP4 fora do perfil H.264/AAC ou da resolucao solicitada.')
    return {'duration': duration, 'height': video['height']}


def dependencies():
    missing = []
    if importlib.util.find_spec('yt_dlp') is None:
        missing.append('py -3 -m pip install -U "yt-dlp[default]"')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        missing.append('winget install --id Gyan.FFmpeg -e')
    if not (shutil.which('deno') or shutil.which('node')):
        missing.append('winget install --id DenoLand.Deno -e')
    if missing:
        print('Instale as dependencias e reabra o terminal:\n' + '\n'.join(missing))
        return None
    return 'deno' if shutil.which('deno') else 'node'


def main(argv=None):
    p = argparse.ArgumentParser(description='Planejar ou baixar somente videos autorizados para a biblioteca privada da TV.')
    p.add_argument('--catalogo', type=Path, default=ROOT / 'site' / 'catalogo.json', help='JSON do catalogo (aceita exportacao do navegador)')
    p.add_argument('--era', type=int, choices=[1990, 2000])
    p.add_argument('--canal', help='ID do canal no catalogo, por exemplo sbt ou fox')
    p.add_argument('--listar-canais', action='store_true', help='Listar IDs de canais presentes no catalogo')
    p.add_argument('--id', action='append', help='ID autorizado (repita para selecionar varios)')
    p.add_argument('--comerciais', action='store_true', help='Somente intervalos')
    p.add_argument('--executar', action='store_true', help='Baixar os itens selecionados; sem esta opcao apenas lista')
    p.add_argument('--confirmar-autorizacao', action='store_true', help='Confirmo que todos os itens selecionados podem ser baixados conforme os termos e direitos aplicaveis')
    a = p.parse_args(argv)
    try:
        catalog = json.loads(a.catalogo.read_text(encoding='utf-8-sig'))
        all_videos = selection(catalog)
        channels = sorted({v.get('channel') for v in all_videos if isinstance(v.get('channel'), str) and v['channel']})
        if a.listar_canais:
            print('Canais no catalogo: ' + ', '.join(channels))
            return 0
        if a.canal and a.canal.lower() not in {channel.lower() for channel in channels}:
            raise ValueError('Canal desconhecido. Canais no catalogo: ' + ', '.join(channels))
        videos = selection(catalog, a.era, a.id, a.comerciais, a.canal)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    pending = [v for v in videos if not media_path(v['id'])]
    print(f'{len(videos)} selecionados | {len(videos)-len(pending)} locais | {len(pending)} pendentes')
    for v in videos:
        print(f"{'OK' if media_path(v['id']) else '--'} {v['id']} | {cap(v)}p max | {v.get('title', '')}")
    print_estimate(pending)
    if not a.executar:
        print('\nSomente planejamento; nenhum download iniciado.')
        return 0
    if not a.confirmar_autorizacao:
        p.error('Confirme os direitos e a autorizacao de download de cada item selecionado antes de usar --confirmar-autorizacao.')
    if not pending:
        return 0
    runtime = dependencies()
    if not runtime:
        return 2
    MEDIA.mkdir(exist_ok=True)
    staging = MEDIA / '.parciais'
    staging.mkdir(exist_ok=True)
    failures = []
    completed = 0
    for i, v in enumerate(pending, 1):
        vid = v['id']
        print(f"\n[{i}/{len(pending)}] {v.get('title', vid)} ({cap(v)}p max)", flush=True)
        if media_path(vid):
            continue
        if shutil.disk_usage(MEDIA).free < 512 * 1024**2:
            print('Menos de 512 MiB livres; interrompendo para proteger o disco.')
            failures.extend(w['id'] for w in pending[i-1:])
            break
        temporary = staging / (vid + '.mp4')
        try:
            if not temporary.is_file():
                subprocess.run(command(v, staging, runtime), check=True)
            meta = probe(temporary, cap(v))
            stat = temporary.stat()
            meta.update(bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
            meta_temp = staging / (vid + '.json')
            meta_temp.write_text(json.dumps(meta), encoding='utf-8')
            os.replace(meta_temp, MEDIA / (vid + '.json'))
            os.replace(temporary, MEDIA / (vid + '.mp4'))
            completed += 1
            print('Disponivel localmente.', flush=True)
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, StopIteration) as exc:
            failures.append(vid)
            print(f'Nao concluido: {exc}. O catalogo original permanece intacto.', flush=True)
            # Never publish a partial/invalid video. Preserve .part fragments for retry.
            if temporary.is_file():
                try:
                    temporary.unlink()
                except OSError:
                    pass
    print(f'\nConcluidos nesta execucao: {completed}; nao concluidos: {len(failures)}')
    if failures:
        print('IDs pendentes: ' + ', '.join(failures))
    return 1 if failures else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('\nInterrompido. Execute novamente para retomar os arquivos pendentes.')
        sys.exit(130)
