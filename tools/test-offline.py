"""Test private media routing, actual MP4 metadata, range requests and download plan without network downloads."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from midia_local import manifest, byte_range


def load(filename, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


server_module = load('iniciar-tv.py', 'tv_server')
downloader = load('baixar-videos.py', 'tv_downloader')


class OfflineTests(unittest.TestCase):
    def test_plan(self):
        catalog = json.loads((ROOT / 'site/catalogo.json').read_text())
        self.assertEqual(len(downloader.selection(catalog)), 52)
        duration, (low, mid, high), unknown = downloader.estimate(catalog)
        self.assertEqual(duration, 93332)
        self.assertEqual(unknown, 0)
        self.assertTrue(7 < low < mid < high < 16)
        self.assertTrue(all(downloader.cap(v) == 360 for v in downloader.selection(catalog, ads=True)))
        self.assertTrue(all(downloader.cap(v) == 360 for v in downloader.selection(catalog, era=1990)))
        for v in catalog:
            cmd = downloader.command(v, Path('test folder'), 'deno')
            self.assertIn('height<='+str(downloader.cap(v)), cmd[cmd.index('--format')+1])
            self.assertIn('--no-playlist', cmd)
        proc = subprocess.run([sys.executable, str(ROOT/'baixar-videos.py'), '--executar'], capture_output=True)
        self.assertEqual(proc.returncode, 2)

    def test_channel_filter(self):
        catalog = json.loads((ROOT / 'site/catalogo.json').read_text(encoding='utf-8'))
        selected = downloader.selection(catalog, era=2000, channel='SBT')
        self.assertTrue(selected)
        self.assertTrue(all(v['channel'] == 'sbt' and v['era'] == 2000 for v in selected))
        ads = downloader.selection(catalog, ads=True, channel='fox')
        self.assertTrue(ads)
        self.assertTrue(all(v['channel'] == 'fox' and v['category'] == 'ads' for v in ads))
        script = str(ROOT / 'baixar-videos.py')
        listing = subprocess.run([sys.executable, script, '--listar-canais'], capture_output=True, text=True)
        self.assertEqual(listing.returncode, 0)
        self.assertIn('sbt', listing.stdout)
        invalid = subprocess.run([sys.executable, script, '--canal', 'inexistente'], capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn('Canal desconhecido', invalid.stderr)

    def test_ranges_and_real_video(self):
        self.assertEqual(byte_range('bytes=-5', 100), (95, 99))
        self.assertEqual(byte_range('bytes=10-', 100), (10, 99))
        self.assertEqual(byte_range('bytes=10-500', 100), (10, 99))
        with self.assertRaises(ValueError):
            byte_range('bytes=100-', 100)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            video_id = 'abcdefghijk'
            file = directory / (video_id + '.mp4')
            # Self-generated 1 second test video, not an external download.
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:s=320x240:r=25', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '1', '-c:v', 'libx264', '-c:a', 'aac', str(file)], check=True)
            meta = downloader.probe(file, 360)
            self.assertEqual(meta['height'], 240)
            self.assertGreater(meta['duration'], .9)
            stat = file.stat()
            meta.update(bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
            (directory/(video_id+'.json')).write_text(json.dumps(meta))
            (directory/'zzzzzzzzzzz.mp4.part').write_bytes(b'incomplete')
            self.assertEqual(list(manifest(directory)['videos']), [video_id])
            self.assertEqual(manifest(directory)['videos'][video_id]['height'], 240)
            class Handler(server_module.Handler):
                media_dir = directory
                def log_message(self, *args): pass
            server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                def get(path, headers=None, method='GET'):
                    conn = HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        conn.request(method, path, headers=headers or {})
                        r = conn.getresponse()
                        return r.status, dict(r.getheaders()), r.read()
                    finally:
                        conn.close()
                status, h, data = get('/midia-local.json')
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(data)['videos'][video_id]['duration'], meta['duration'])
                url = '/midia/'+video_id+'.mp4'
                status, h, data = get(url, {'Range':'bytes=5-19'})
                self.assertEqual((status, len(data)), (206, 15))
                self.assertEqual(data, file.read_bytes()[5:20])
                self.assertEqual(h['Content-Range'], f'bytes 5-19/{stat.st_size}')
                self.assertEqual(get(url, {'Range':'bytes=99999999-'})[0], 416)
                self.assertEqual(get(url, method='HEAD')[0], 200)
                self.assertEqual(get('/midia/../catalogo.json')[0], 404)
                self.assertEqual(get('/midia/zzzzzzzzzzz.mp4')[0], 404)
                self.assertEqual(get('/midia/')[0], 404)
                self.assertEqual(get('/index.html')[0], 200)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
