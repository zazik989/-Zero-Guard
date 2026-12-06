# -*- coding: utf-8 -*-
"""Tiny Python 2.7 loader compiled by build.py."""
import sys

ENTRY = 'gui.mods.zero_guard.main'
PACKAGE = 'gui.mods.zero_guard'
RES_DIR = 'scripts/client/gui/mods/zero_guard'
_impl = None


def _log(text):
    try:
        import debug_utils
        debug_utils.LOG_NOTE('[ZeroGuard/loader] ' + text)
    except Exception:
        pass


def _read(vfs_path):
    try:
        import ResMgr
        section = ResMgr.openSection(vfs_path)
        if section is None:
            return None
        return str(section.asBinary)
    except Exception:
        return None


class _Finder(object):
    """Fallback loader for .py files mounted inside this .mtmod."""
    def find_module(self, fullname, path=None):
        if fullname != PACKAGE and not fullname.startswith(PACKAGE + '.'):
            return None
        tail = fullname[len(PACKAGE):].replace('.', '/')
        if _read(RES_DIR + tail + '.py') is None:
            if _read(RES_DIR + tail + '/__init__.py') is None:
                return None
        return self

    def load_module(self, fullname):
        if fullname in sys.modules:
            return sys.modules[fullname]
        tail = fullname[len(PACKAGE):].replace('.', '/')
        file_name = RES_DIR + tail + '.py'
        source = _read(file_name)
        is_package = False
        if source is None:
            file_name = RES_DIR + tail + '/__init__.py'
            source = _read(file_name)
            is_package = True
        if source is None:
            raise ImportError('ZeroGuard source is absent: ' + fullname)
        import types
        module = types.ModuleType(fullname)
        module.__file__ = file_name
        module.__loader__ = self
        if is_package:
            module.__path__ = [file_name.rsplit('/', 1)[0]]
        sys.modules[fullname] = module
        try:
            source = source.replace('\r\n', '\n').replace('\r', '\n')
            if not source.endswith('\n'):
                source = source + '\n'
            eval(compile(source, file_name, 'exec'), module.__dict__)
        except Exception:
            del sys.modules[fullname]
            raise
        return module


def _install_fallback():
    for finder in sys.meta_path:
        if getattr(finder, '__class__', None) is _Finder:
            return
    sys.meta_path.insert(0, _Finder())


def init():
    global _impl
    try:
        __import__(ENTRY)
        _impl = sys.modules[ENTRY]
        _impl.init()
        _log('loaded')
    except Exception:
        _log('engine importer refused: ' + repr(sys.exc_info()[1]))
        try:
            _install_fallback()
            __import__(ENTRY)
            _impl = sys.modules[ENTRY]
            _impl.init()
            _log('loaded by ResMgr fallback')
        except Exception:
            _log('fallback load failed: ' + repr(sys.exc_info()[1]))


def fini():
    try:
        if _impl is not None:
            _impl.fini()
    except Exception:
        _log('fini failed')


def onAccountBecomePlayer():
    try:
        if _impl is not None:
            _impl.onAccountBecomePlayer()
    except Exception:
        _log('account event failed: ' + repr(sys.exc_info()[1]))


def onAccountBecomeNonPlayer():
    try:
        if _impl is not None:
            _impl.onAccountBecomeNonPlayer()
    except Exception:
        _log('account exit event failed: ' + repr(sys.exc_info()[1]))


def onAccountShowGUI(ctx):
    try:
        if _impl is not None:
            _impl.onAccountShowGUI(ctx)
    except Exception:
        _log('account GUI event failed: ' + repr(sys.exc_info()[1]))


def onAvatarBecomePlayer():
    try:
        if _impl is not None:
            _impl.onAvatarBecomePlayer()
    except Exception:
        _log('avatar event failed: ' + repr(sys.exc_info()[1]))
