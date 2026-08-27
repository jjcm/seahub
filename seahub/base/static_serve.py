# Copyright (c) 2012-2026 Seafile Ltd.
"""Static file serving that prefers precompressed siblings.

When a request accepts brotli or gzip and a ``.br``/``.gz`` sibling of the
requested file exists (see the ``precompress_static`` management command),
serve the sibling instead. ``django.views.static.serve`` already derives
``Content-Type`` and ``Content-Encoding`` from the sibling's file name, so the
response stays correct; ``Vary: Accept-Encoding`` is added so caches keep the
encoded and identity variants apart.
"""

import os
import posixpath

from django.utils.cache import patch_vary_headers
from django.utils._os import safe_join
from django.views.static import serve as django_static_serve

_ENCODING_SIBLINGS = (('br', '.br'), ('gzip', '.gz'))


def _accepted_encodings(request):
    header = request.headers.get('Accept-Encoding', '')
    return {token.split(';', 1)[0].strip().lower()
            for token in header.split(',') if token.strip()}


def serve(request, path, document_root=None, **kwargs):
    accepted = _accepted_encodings(request)
    normalized = posixpath.normpath(path).lstrip('/')
    for encoding, suffix in _ENCODING_SIBLINGS:
        if encoding not in accepted:
            continue
        try:
            fullpath = safe_join(document_root, normalized + suffix)
        except Exception:
            break
        if os.path.isfile(fullpath):
            response = django_static_serve(request, normalized + suffix,
                                           document_root=document_root, **kwargs)
            patch_vary_headers(response, ('Accept-Encoding',))
            return response
    response = django_static_serve(request, path, document_root=document_root, **kwargs)
    patch_vary_headers(response, ('Accept-Encoding',))
    return response
