import importlib.util
import logging
import sys
import types


messages = []


class _SMType(object):
    Warning = 'warning'


class _SystemMessages(object):
    SM_TYPE = _SMType()

    @staticmethod
    def pushMessage(text, type=None, messageData=None):
        messages.append((text, type, messageData))


class RandomEntity(object):
    def queue(self, ctx, callback=None):
        return 'original called'
    def _goToQueueUI(self):
        return 'queue'
    def _exitFromQueueUI(self):
        return 'hangar'


def package(name):
    mod = types.ModuleType(name)
    mod.__path__ = []
    sys.modules[name] = mod
    return mod


package('gui')
sys.modules['gui'].SystemMessages = _SystemMessages
package('gui.prb_control')
package('gui.prb_control.entities')
package('gui.prb_control.entities.random')
package('gui.prb_control.entities.random.pre_queue')
entity = types.ModuleType('gui.prb_control.entities.random.pre_queue.entity')
entity.RandomEntity = RandomEntity
sys.modules[entity.__name__] = entity

spec = importlib.util.spec_from_file_location(
    'zero_guard_under_test',
    'src/res/scripts/client/gui/mods/zero_guard/main.py'
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod._logger.addHandler(logging.NullHandler())
mod.init()
results = []
RandomEntity().queue(object(), results.append)
assert len(messages) == 1
assert results == [False]
assert 'Случайный бой заблокирован' in messages[0][0]
assert messages[0][1] == 'warning'
mod._enabled = False
assert RandomEntity().queue(object()) == 'original called'
player = types.SimpleNamespace(databaseID=123)
sys.modules['BigWorld'] = types.SimpleNamespace(player=lambda: player)
mod._account_id = (123, 100)
mod.onAccountBecomeNonPlayer()
mod.onAccountBecomePlayer()
assert mod._enabled is False
mod.onAccountShowGUI({'databaseID': 123, 'sessionStartedAt': 100})
assert mod._enabled is False
mod.onAccountShowGUI({'databaseID': 456, 'sessionStartedAt': 101})
assert mod._enabled is True
results = []
RandomEntity().queue(object(), results.append)
assert results == [False]
print('PASS: disabled persists across battle; changing account re-enables protection.')

roots = []
class Text(object):
    def __init__(self, text):
        self.text = text
    def hitTest(self, pos):
        return True
cursor = types.SimpleNamespace(visible=True, position=(0.43, -0.36))
sys.modules['GUI'] = types.SimpleNamespace(Text=Text, addRoot=roots.append, delRoot=roots.remove, mcursor=lambda: cursor)
sys.modules['Keys'] = types.SimpleNamespace(KEY_LEFTMOUSE=1, KEY_F10=2, KEY_LCONTROL=3, KEY_RCONTROL=4, KEY_LSHIFT=5, KEY_RSHIFT=6)
sys.modules['BigWorld'].isKeyDown = lambda key: key in (3, 5)
event = types.SimpleNamespace(key=1, isKeyDown=lambda: True, isRepeatedEvent=lambda: False)
mod.onAccountShowGUI({'databaseID': 456, 'sessionStartedAt': 101})
assert len(roots) == 1 and 'ВКЛ' in roots[0].text
mod._on_key(event)
assert not mod._enabled and 'ВЫКЛ' in roots[0].text
cursor.position = (0, 0.94)
mod._on_key(event)
assert not mod._enabled
event.key = 2
mod._on_key(event)
assert mod._enabled and 'ВКЛ' in roots[0].text
mod._on_key(event)
assert not mod._enabled
assert RandomEntity()._goToQueueUI() == 'queue'
assert not roots
assert RandomEntity()._exitFromQueueUI() == 'hangar'
assert len(roots) == 1 and not mod._enabled
mod.onAvatarBecomePlayer()
assert not roots and not mod._enabled
mod.onAccountShowGUI({'databaseID': 456, 'sessionStartedAt': 101})
assert len(roots) == 1 and not mod._enabled
mod.onAccountShowGUI({'databaseID': 456, 'sessionStartedAt': 102})
assert mod._enabled
print('PASS: hangar button displays state, toggles and is removed when leaving.')
