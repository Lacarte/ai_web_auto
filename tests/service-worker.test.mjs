import test from 'node:test';
import assert from 'node:assert/strict';
import { WebSocketClient } from '../ai-web-auto-extension/js/modules/ws-client.js';
import { MessageRouter } from '../ai-web-auto-extension/js/modules/message-router.js';

test('closed or overlapping bound commands cannot select another tab', async t => {
  const listener = { addListener() {} };
  const removed = [];
  const replies = [];
  const { promise, resolve } = Promise.withResolvers();
  globalThis.chrome = {
    storage: { onChanged: listener }, runtime: { onMessage: listener },
    alarms: { create() {}, onAlarm: listener }, debugger: { onDetach: listener },
    tabs: {
      onRemoved: listener, onUpdated: listener,
      async get(id) {
        if (id === 10) await promise;
        if (id === 30) throw new Error('closed');
        return { id };
      },
      async remove(id) { removed.push(id); },
    },
    webRequest: { onBeforeRequest: listener, onCompleted: listener, onBeforeRedirect: listener, onErrorOccurred: listener },
  };
  t.after(() => { delete globalThis.chrome; });
  let dispatch;
  t.mock.method(WebSocketClient.prototype, '_loadSettings', () => {});
  t.mock.method(WebSocketClient.prototype, 'connect', () => {});
  t.mock.method(WebSocketClient.prototype, 'onCommand', fn => { dispatch = fn; });
  t.mock.method(WebSocketClient.prototype, 'sendResponse', (...args) => replies.push(args));
  t.mock.method(MessageRouter.prototype, 'logTask', () => {});
  await import('../ai-web-auto-extension/js/service-worker.js');
  const close = id => dispatch({ id, action: 'close_tab', params: { tab_id: id } });
  const first = close(10);
  await close(20);
  resolve();
  await first;
  await close(30);
  assert.deepEqual(removed, [20, 10]);
  assert.deepEqual(replies.at(-1), [30, 'failure', {}, 'Bound tab 30 is closed']);
});
