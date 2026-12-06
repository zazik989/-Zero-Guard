# -*- coding: utf-8 -*-
"""Zero Guard for Mir Tankov / Lesta, Python 2.7.

The 1.47 client was inspected locally: RandomEntity._doQueue() calls
BigWorld.player().enqueueRandom().  This patch stops that call before the
network request.  It deliberately does not patch the common pre-queue base,
so ranked, event, training, Frontline, etc. keep their normal behaviour.
"""
import logging
import traceback

MOD_NAME = 'Zero Guard'
LOG_PREFIX = '[ZeroGuard]'
_patched = False
_original_random_queue = None
_original_queue_ui = None
_original_exit_queue_ui = None
_warned = False
_enabled = True
_in_hangar = False
_subscribed = False
_account_id = None
_button = None
_button_script = None
_logger = logging.getLogger('ZeroGuard')


def _notice():
    global _warned
    try:
        from gui import SystemMessages
        SystemMessages.pushMessage(
            u'Случайный бой заблокирован: включена защита аккаунта-нолика. Другие режимы не ограничены.',
            type=SystemMessages.SM_TYPE.Warning,
            messageData={'header': u'Zero Guard'}
        )
    except Exception:
        _logger.error('%s cannot show warning:\n%s', LOG_PREFIX, traceback.format_exc())
    _warned = True


def _blocked_random_queue(self, ctx, callback=None):
    """Reject before the base queue method starts request processing."""
    if not _enabled:
        return _original_random_queue(self, ctx, callback=callback)
    _logger.warning('%s blocked RandomEntity.queue (random battle)', LOG_PREFIX)
    _notice()
    if callback is not None:
        callback(False)
    return None


def _status():
    _update_button()
    try:
        from gui import SystemMessages
        if _enabled:
            text = u'Защита ВКЛЮЧЕНА: случайный бой заблокирован. Ctrl+Shift+F10 — переключить.'
        else:
            text = u'Защита ВЫКЛЮЧЕНА: случайный бой разрешён! Ctrl+Shift+F10 — включить.'
        SystemMessages.pushMessage(text, type=SystemMessages.SM_TYPE.Warning,
                                   messageData={'header': u'Zero Guard'})
    except Exception:
        _logger.error('%s cannot show status:\n%s', LOG_PREFIX, traceback.format_exc())


def _toggle():
    global _enabled
    if not _in_hangar:
        return
    _enabled = not _enabled
    _logger.warning('%s guard toggled: enabled=%s', LOG_PREFIX, _enabled)
    _status()


def _update_button():
    if _button is None:
        return
    try:
        if _enabled:
            _button.text = u'ЗАЩИТА НОЛИКА: ВКЛ'
            _button.colour = (110, 255, 110, 255)
        else:
            _button.text = u'ЗАЩИТА НОЛИКА: ВЫКЛ'
            _button.colour = (255, 110, 80, 255)
    except Exception:
        _logger.error('%s cannot update button:\n%s', LOG_PREFIX, traceback.format_exc())


def _hide_button():
    global _button
    global _button_script
    if _button is not None:
        try:
            import GUI
            GUI.delRoot(_button)
        except Exception:
            _logger.error('%s cannot remove button:\n%s', LOG_PREFIX, traceback.format_exc())
    _button = None
    _button_script = None


def _show_button():
    global _button
    global _button_script
    if _button is not None:
        _update_button()
        return
    try:
        import GUI
        button = GUI.Text(u'ЗАЩИТА НОЛИКА: ВКЛ')
        button.horizontalPositionMode = 'CLIP'
        button.verticalPositionMode = 'CLIP'
        button.position = (0.43, -0.36, 0.1)
        button.horizontalAnchor = 'CENTER'
        button.verticalAnchor = 'CENTER'
        GUI.addRoot(button)
        _button = button
        _update_button()
        _logger.info('%s hangar button created', LOG_PREFIX)
    except Exception:
        _logger.error('%s cannot create hangar button:\n%s', LOG_PREFIX, traceback.format_exc())


def _on_key(event):
    try:
        import BigWorld
        import Keys
        if not _in_hangar or not event.isKeyDown():
            return
        if event.isRepeatedEvent():
            return
        if event.key == Keys.KEY_LEFTMOUSE and _button is not None:
            import GUI
            cursor = GUI.mcursor()
            pos = cursor.position
            # Restrict the global mouse listener to the visible label, never
            # rely on TextGUIComponent.hitTest (its bounds may cover the UI).
            if cursor.visible and 0.28 <= pos[0] <= 0.58 and -0.395 <= pos[1] <= -0.325:
                _toggle()
            return
        if event.key != Keys.KEY_F10:
            return
        ctrl = BigWorld.isKeyDown(Keys.KEY_LCONTROL) or BigWorld.isKeyDown(Keys.KEY_RCONTROL)
        shift = BigWorld.isKeyDown(Keys.KEY_LSHIFT) or BigWorld.isKeyDown(Keys.KEY_RSHIFT)
        if ctrl and shift:
            _toggle()
    except Exception:
        _logger.error('%s key handler failed:\n%s', LOG_PREFIX, traceback.format_exc())


def onAccountBecomePlayer():
    # The account identifier is not available yet; inspect showGUI context.
    pass


def onAccountBecomeNonPlayer():
    global _in_hangar
    _in_hangar = False
    _hide_button()


def onAvatarBecomePlayer():
    global _in_hangar
    _in_hangar = False
    _hide_button()
    _logger.info('%s battle entered: hangar button hidden', LOG_PREFIX)


def _enter_queue_ui(self, *args, **kwargs):
    global _in_hangar
    _in_hangar = False
    _hide_button()
    return _original_queue_ui(self, *args, **kwargs)


def _leave_queue_ui(self, *args, **kwargs):
    global _in_hangar
    result = _original_exit_queue_ui(self, *args, **kwargs)
    _in_hangar = True
    _show_button()
    return result


def onAccountShowGUI(ctx):
    global _in_hangar
    global _enabled
    global _account_id
    try:
        account_id = ctx.get('databaseID')
        if not account_id:
            raise ValueError('databaseID missing from showGUI')
        session = ctx.get('sessionStartedAt')
        account_session = (account_id, session) if session else (account_id, None)
        if _account_id != account_session:
            _enabled = True
            _account_id = account_session
            _logger.info('%s account session changed: guard enabled', LOG_PREFIX)
    except Exception:
        _enabled = True
        _account_id = None
        _logger.error('%s cannot identify account session; guard enabled:\n%s', LOG_PREFIX, traceback.format_exc())
    _in_hangar = True
    _show_button()
    _status()


def _install():
    global _patched
    global _original_random_queue
    global _original_queue_ui
    global _original_exit_queue_ui
    if _patched:
        return
    try:
        from gui.prb_control.entities.random.pre_queue.entity import RandomEntity
        original = getattr(RandomEntity, 'queue', None)
        if original is None:
            raise AttributeError('RandomEntity.queue is absent')
        _original_random_queue = original
        _original_queue_ui = RandomEntity._goToQueueUI
        _original_exit_queue_ui = RandomEntity._exitFromQueueUI
        RandomEntity.queue = _blocked_random_queue
        RandomEntity._goToQueueUI = _enter_queue_ui
        RandomEntity._exitFromQueueUI = _leave_queue_ui
        _patched = True
        _logger.info('%s installed: RandomEntity.queue -> block', LOG_PREFIX)
    except Exception:
        _logger.error('%s cannot install random-queue guard:\n%s', LOG_PREFIX, traceback.format_exc())


def init():
    global _subscribed
    _logger.setLevel(logging.INFO)
    _logger.info('%s loading', LOG_PREFIX)
    _install()
    try:
        from gui import InputHandler
        InputHandler.g_instance.onKeyDown += _on_key
        _subscribed = True
        _logger.info('%s hotkey subscribed', LOG_PREFIX)
    except Exception:
        _logger.error('%s hotkey unavailable; guard remains enabled:\n%s', LOG_PREFIX, traceback.format_exc())


def fini():
    global _subscribed
    _hide_button()
    if _subscribed:
        try:
            from gui import InputHandler
            InputHandler.g_instance.onKeyDown -= _on_key
        except Exception:
            _logger.error('%s failed to unsubscribe hotkey', LOG_PREFIX)
        _subscribed = False
    # Do not restore a monkeypatch here: another mod may have chained over it;
    # the process exits immediately afterwards.
    _logger.info('%s unloaded (patched=%s)', LOG_PREFIX, _patched)
