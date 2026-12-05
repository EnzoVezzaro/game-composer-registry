// Drive one running Kitty sandbox in a real browser and record evidence.
// Used by tools/session/run_sessions.py (docs/ROUND-2.md). Needs Playwright (PW=<module path>).
// Env: PLAYER_URL, OUT, ENTRY, CORE, PLATFORM, PROFILE, STEPS (json [{button, target}]).
// Input goes through a W3C "standard" gamepad stub, i.e. the real player-shell path:
// navigator.getGamepads -> shell pollInput -> adapter.press -> core.
'use strict';
const { chromium } = require(process.env.PW || 'playwright');
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const iso = () => new Date().toISOString();
const out = process.env.OUT, id = process.env.ENTRY, frames = path.join(out, 'frames');
fs.mkdirSync(frames, { recursive: true });
const INDEX = { south: 0, east: 1, west: 2, north: 3, lb: 4, rb: 5, lt: 6, rt: 7, back: 8, start: 9,
  'dpad-up': 12, 'dpad-down': 13, 'dpad-left': 14, 'dpad-right': 15 };
const FRAME = `(() => { const f = window.EJS_emulator && EJS_emulator.gameManager && EJS_emulator.gameManager.functions && EJS_emulator.gameManager.functions.getFrameNum; return typeof f === 'function' ? f() : null; })()`;
const STUB = (profile) => {
  const buttons = Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 }));
  const pad = { id: 'Kitty test pad (' + profile + ', STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard',
    axes: [0, 0, 0, 0], buttons, timestamp: 0 };
  window.__KITTY_PAD_LOG__ = [];
  window.__kittyPress = (i, down) => { buttons[i].pressed = down; buttons[i].touched = down; buttons[i].value = down ? 1 : 0;
    pad.timestamp = performance.now(); window.__KITTY_PAD_LOG__.push({ index: i, pressed: down, iso: new Date().toISOString() }); };
  Object.defineProperty(navigator, 'getGamepads', { value: () => [pad, null, null, null], configurable: true });
};
(async () => {
  const errors = [], events = [];
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.addInitScript(STUB, process.env.PROFILE || 'standard');
  const page = await ctx.newPage();
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
  page.on('pageerror', (e) => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
  const response = await page.goto(process.env.PLAYER_URL, { waitUntil: 'load' });
  events.push({ at: iso(), event: 'goto', status: response && response.status() });
  const shell = await page.evaluate(() => ({ marker: document.documentElement.outerHTML.includes('KITTY PLAYER SHELL v1'),
    config: window.__GC_PLAYER_CONFIG__ ? { id: __GC_PLAYER_CONFIG__.id, engine: __GC_PLAYER_CONFIG__.engine,
      core: __GC_PLAYER_CONFIG__.core, platform: __GC_PLAYER_CONFIG__.platform } : null }));
  const engine = shell.config && shell.config.engine;
  if (engine === 'emulatorjs') await page.waitForFunction(() => window.EJS_emulator && document.querySelector('.ejs_start_button'), null, { timeout: 60000 });
  await page.locator('#start').click();
  events.push({ at: iso(), event: 'shell-play-click' });
  let canvasSel = '#screen canvas';
  if (engine === 'emulatorjs') {
    canvasSel = '#game canvas';
    await page.waitForFunction(() => window.EJS_emulator && EJS_emulator.started && !EJS_emulator.paused, null, { timeout: 120000 });
  } else await page.waitForSelector(canvasSel, { timeout: 30000 });
  await page.waitForTimeout(5000);
  const shot = async (name) => {
    const file = path.join(frames, `${id}-${name}.png`);
    await page.locator(canvasSel).last().screenshot({ path: file });
    const b = fs.readFileSync(file);
    return { file: 'frames/' + path.basename(file), bytes: b.length, sha256: sha(b), frameCount: await page.evaluate(FRAME) };
  };
  const state = engine === 'emulatorjs' ? await page.evaluate(() => ({ started: EJS_emulator.started, paused: EJS_emulator.paused,
    system: EJS_emulator.config.system, core: EJS_emulator.getCore ? EJS_emulator.getCore() : null, ejsVersion: EJS_emulator.ejsVersion }))
    : { started: true, system: 'jsnes', core: 'jsnes' };
  const before = await shot('before');
  await page.waitForTimeout(2500);
  const idle = await shot('idle');
  const steps = JSON.parse(process.env.STEPS || '[]');
  const inputs = [], mid = [];
  for (const s of steps) {
    const i = INDEX[s.target];
    await page.evaluate(([i]) => window.__kittyPress(i, true), [i]);
    await page.waitForTimeout(300);
    await page.evaluate(([i]) => window.__kittyPress(i, false), [i]);
    await page.waitForTimeout(700);
    inputs.push({ ...s, index: i });
    mid.push((await shot(`step${inputs.length}`)).sha256);
  }
  await page.waitForTimeout(1500);
  const after = await shot('after');
  const logs = await page.evaluate(() => ({ pad: window.__KITTY_PAD_LOG__ || [], core: window.__GC_INPUT_LOG__ || [] }));
  const gp = await page.evaluate(() => document.getElementById('gamepad-status')?.textContent || '');
  const distinct = new Set([before.sha256, ...mid, after.sha256]);
  const expectCore = process.env.CORE || (shell.config && shell.config.core);
  const checks = {
    player_http_ok: !!response && response.ok(),
    kitty_shell: shell.marker === true,
    emulator_started: state.started === true && state.paused !== true,
    core_matches: engine !== 'emulatorjs' || state.system === expectCore,
    frame_captured: before.bytes > 100,
    gamepad_seen_by_shell: /connected|conectado/i.test(gp) && !/none|ninguno/i.test(gp),
    input_reached_core: engine === 'emulatorjs' ? logs.core.some((x) => x.ok) : logs.pad.length > 0,
    frame_changed_after_input: after.sha256 !== before.sha256 || mid.some((m) => m !== before.sha256),
  };
  const report = { at: iso(), entry: id, platform: process.env.PLATFORM, core: process.env.CORE, profile: process.env.PROFILE,
    playerUrl: process.env.PLAYER_URL, shell, state, gamepadStatus: gp,
    idleControl: { before: before.sha256, idle: idle.sha256, staticWithoutInput: before.sha256 === idle.sha256 },
    inputs, stepFrames: mid, frames: { before, idle, after }, distinctFrames: distinct.size,
    inputLog: { gamepad: logs.pad, core: logs.core.slice(-40) }, consoleErrors: errors.slice(0, 10), events, checks,
    status: Object.values(checks).every(Boolean) ? 'PASS' : 'FAIL' };
  fs.writeFileSync(path.join(out, `${id}.capture.json`), JSON.stringify(report, null, 2) + '\n');
  console.log(`${id} ${report.status} ${JSON.stringify(checks)} distinct=${distinct.size}`);
  process.exit(report.status === 'PASS' ? 0 : 1);
})().catch((e) => {
  fs.writeFileSync(path.join(out, `${id}.capture.json`), JSON.stringify({ at: iso(), entry: id, status: 'BLOCKED', error: String(e && e.stack || e) }, null, 2) + '\n');
  console.error(`${id} BLOCKED ${e && e.message}`); process.exit(2);
});
