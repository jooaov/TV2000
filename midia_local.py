"""Private offline library helpers. Only final, non-symlink MP4s are served."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / 'midia'
ID = re.compile(r'[A-Za-z0-9_-]{11}\Z')


def media_path(video_id, directory=MEDIA):
    if not isinstance(video_id, str) or not ID.fullmatch(video_id):
        return None
    path = directory / (video_id + '.mp4')
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
            return None
        return path
    except OSError:
        return None


def manifest(directory=MEDIA):
    result = {}
    for path in directory.glob('*.mp4'):
        video_id = path.stem
        final = media_path(video_id, directory)
        if final is None:
            continue
        try:
            stat = final.stat()
            item = {'bytes': stat.st_size}
        except OSError:
            continue
        # Downloader writes metadata from ffprobe. Manually imported files work too.
        try:
            meta_path = directory / (video_id + '.json')
            if not meta_path.is_symlink():
                meta = json.loads(meta_path.read_text(encoding='utf-8'))
                if meta.get('bytes') == stat.st_size and meta.get('mtime_ns') == stat.st_mtime_ns:
                    dur = meta.get('duration')
                    if isinstance(dur, (int, float)) and math.isfinite(dur) and dur > 0:
                        item['duration'] = dur
                    if isinstance(meta.get('height'), int) and meta['height'] > 0:
                        item['height'] = meta['height']
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        result[video_id] = item
    return {'version': 1, 'videos': result}


def byte_range(header, size):
    """Return inclusive (start, end); reject unsupported/malformed ranges."""
    if size <= 0:
        raise ValueError('empty file')
    match = re.fullmatch(r'bytes=(\d*)-(\d*)', header or '')
    if not match or not any(match.groups()):
        raise ValueError('invalid range')
    first, last = match.groups()
    if not first:
        count = int(last)
        if count <= 0:
            raise ValueError('invalid suffix')
        return max(0, size - count), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start >= size or end < start:
        raise ValueError('out of range')
    return start, end
