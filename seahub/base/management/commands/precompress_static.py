# Copyright (c) 2012-2026 Seafile Ltd.
"""Generate gzip (and brotli, when available) siblings for compressible
static/media files so they can be served precompressed.

Run after ``collectstatic`` (``make dist`` does this). The static file view
picks up the ``.gz``/``.br`` siblings when the client accepts them.
"""

import gzip
import os

from django.conf import settings
from django.core.management.base import BaseCommand

try:
    import brotli
except ImportError:
    brotli = None

COMPRESSIBLE_EXTS = {
    '.js', '.css', '.svg', '.json', '.txt', '.html', '.xml', '.map',
    '.ttf', '.eot', '.otf', '.wasm',
}

MIN_SIZE = 1024


class Command(BaseCommand):
    help = 'Create .gz/.br siblings for compressible files under MEDIA_ROOT.'

    def add_arguments(self, parser):
        parser.add_argument('--root', default=settings.MEDIA_ROOT,
                            help='Directory to walk (default: MEDIA_ROOT).')

    def handle(self, *args, **options):
        root = options['root']
        n_gz = n_br = 0
        for dirpath, _, filenames in os.walk(root):
            for name in filenames:
                ext = os.path.splitext(name)[1].lower()
                if ext not in COMPRESSIBLE_EXTS:
                    continue
                path = os.path.join(dirpath, name)
                try:
                    stat = os.stat(path)
                except OSError:
                    continue
                if stat.st_size < MIN_SIZE:
                    continue
                with open(path, 'rb') as f:
                    data = f.read()

                gz_path = path + '.gz'
                if self._stale(gz_path, stat):
                    with open(gz_path, 'wb') as out:
                        with gzip.GzipFile(fileobj=out, mode='wb',
                                           compresslevel=9, mtime=0) as gz:
                            gz.write(data)
                    n_gz += 1

                if brotli is not None:
                    br_path = path + '.br'
                    if self._stale(br_path, stat):
                        with open(br_path, 'wb') as out:
                            out.write(brotli.compress(data, quality=11))
                        n_br += 1

        self.stdout.write('precompress_static: wrote %d .gz and %d .br files under %s'
                          % (n_gz, n_br, root))

    @staticmethod
    def _stale(sibling, src_stat):
        try:
            return os.stat(sibling).st_mtime < src_stat.st_mtime
        except OSError:
            return True
