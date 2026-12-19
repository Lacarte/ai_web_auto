// Keep only request IDs and timing. Tracking starts before navigation, not when the wait begins.
export function trackRequests({ webRequest, tabs }) {
  const activity = new Map();
  const filter = { urls: ['<all_urls>'] };
  webRequest.onBeforeRequest.addListener(({ tabId, requestId }) => {
    if (tabId < 0) return;
    const state = activity.get(tabId) ?? { pending: new Set() };
    state.pending.add(requestId);
    activity.set(tabId, state);
  }, filter);
  const finish = ({ tabId, requestId }) => {
    const state = activity.get(tabId);
    if (state?.pending.delete(requestId)) state.last = Date.now();
  };
  webRequest.onCompleted.addListener(finish, filter);
  webRequest.onErrorOccurred.addListener(finish, filter);
  webRequest.onBeforeRedirect.addListener(finish, filter);
  tabs.onRemoved.addListener(tabId => activity.delete(tabId));

  return async (tabId, started) => {
    const tab = await tabs.get(tabId);
    const state = activity.get(tabId);
    return tab.status === 'complete' && !state?.pending.size &&
      Date.now() - Math.max(started, state?.last ?? 0) >= 500;
  };
}

export async function waitForCondition({ params = {}, timeout }, tabId, findPos, networkIdle, sleep) {
  const condition = params.condition ?? 'time';
  const value = params.value || params.selector;
  const limit = Number(params.timeout ?? timeout ?? 10000);
  if (!Number.isFinite(limit) || limit <= 0) throw new Error('Invalid wait timeout');
  const start = Date.now();
  const deadline = start + limit;
  if (condition === 'time') {
    const delay = Number(value ?? 1000);
    if (!Number.isFinite(delay) || delay < 0 || delay > limit) throw new Error('Invalid delay or delay exceeds timeout');
    await sleep(delay);
    return;
  }
  while (Date.now() < deadline) {
    let ready;
    if (condition === 'network_idle') {
      ready = await networkIdle(tabId, start);
    } else if (condition === 'element_visible' || condition === 'element_hidden') {
      if (!value) throw new Error('Missing wait selector');
      const pos = await findPos(tabId, value, true);
      if (!pos) throw new Error('Could not inspect element');
      const visible = pos.found && pos.visible;
      ready = condition === 'element_visible' ? visible : !visible;
    } else {
      throw new Error(`Unknown wait condition: ${condition}`);
    }
    const remaining = deadline - Date.now();
    if (remaining <= 0) break;
    if (ready) return;
    await sleep(Math.min(150, remaining));
  }
  throw new Error(`Timed out after ${limit}ms waiting for ${condition} ${value ?? ''}`.trim());
}
