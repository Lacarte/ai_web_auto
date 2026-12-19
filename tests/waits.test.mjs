import test from 'node:test';
import assert from 'node:assert/strict';
import { trackRequests, waitForCondition } from '../ai-web-auto-extension/js/modules/waits.js';

function clock(t) {
  let now = 0;
  t.mock.method(Date, 'now', () => now);
  return async ms => { now += ms; };
}

function event() {
  return { addListener(fn) { this.emit = fn; } };
}

function network() {
  const webRequest = {
    onBeforeRequest: event(), onCompleted: event(), onBeforeRedirect: event(), onErrorOccurred: event(),
  };
  const tabs = { onRemoved: event(), get: async () => ({ status: 'complete' }) };
  const idle = trackRequests({ webRequest, tabs });
  return { idle, webRequest, tabs };
}

test('missing price reports the selector at the configured deadline', async t => {
  const sleep = clock(t);
  const params = { condition: 'element_visible', value: '#price', timeout: 425 };
  const missing = async () => ({ found: false });
  await assert.rejects(waitForCondition({ params, timeout: 1425 }, 1, missing, null, sleep), /425ms.*#price/);
  assert.equal(Date.now(), 425);
});

test('a hidden element is present but not visible, and polling does not scroll', async t => {
  const sleep = clock(t);
  const params = { condition: 'element_hidden', value: '#loader' };
  const lookup = async (tab, selector, inspectOnly) => {
    assert.deepEqual([tab, selector, inspectOnly], [2, '#loader', true]);
    return { found: true, visible: Date.now() < 250 };
  };
  await waitForCondition({ params }, 2, lookup, null, sleep);
  assert.equal(Date.now(), 300);
});

test('unresolved requests prevent idle even when the page has loaded', async t => {
  const sleep = clock(t);
  const { idle, webRequest } = network();
  webRequest.onBeforeRequest.emit({ tabId: 2, requestId: 'price' });
  const params = { condition: 'network_idle' };
  await assert.rejects(waitForCondition({ params, timeout: 800 }, 2, null, idle, sleep), /800ms.*network_idle/);
  assert.equal(await idle(3, 0), true);
});

test('idle requires a quiet interval after the last request finishes or fails', async t => {
  const sleep = clock(t);
  const { idle, webRequest, tabs } = network();
  const first = { tabId: 1, requestId: 'one' };
  const second = { tabId: 1, requestId: 'two' };
  webRequest.onBeforeRequest.emit(first);
  webRequest.onBeforeRequest.emit(second);
  webRequest.onCompleted.emit(first);
  await sleep(600);
  assert.equal(await idle(1, 0), false);
  webRequest.onErrorOccurred.emit(second);
  await sleep(499);
  assert.equal(await idle(1, 0), false);
  await sleep(1);
  assert.equal(await idle(1, 0), true);
  webRequest.onBeforeRequest.emit(first);
  tabs.onRemoved.emit(1);
  assert.equal(await idle(1, 0), true);
});

test('unknown conditions and impossible delays fail explicitly', async t => {
  const sleep = clock(t);
  for (const condition of ['unknown', 'time']) {
    await assert.rejects(waitForCondition({ params: { condition, value: 500 }, timeout: 200 }, 1, null, null, sleep));
  }
  assert.equal(Date.now(), 0);
});
