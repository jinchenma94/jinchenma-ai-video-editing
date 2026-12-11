#!/usr/bin/env node
import { spawn, spawnSync } from 'node:child_process';
import { constants, createReadStream } from 'node:fs';
import { access, mkdtemp, realpath, rm, stat } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join, resolve, sep } from 'node:path';
import { parseArgs } from 'node:util';

const args = parseArgs({ allowPositionals: true, options: {
  serve: { type: 'boolean' }, port: { type: 'string', default: '0' }, chrome: { type: 'string' },
} });
const mime = {
  '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.gif': 'image/gif', '.mp4': 'video/mp4', '.webm': 'video/webm',
  '.m4a': 'audio/mp4', '.wav': 'audio/wav',
};

async function serve(root, port) {
  const server = createServer(async (req, res) => {
    try {
      const name = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
      const file = await realpath(resolve(root, '.' + (name === '/' ? '/index.html' : name)));
      if (!file.startsWith(root + sep)) return res.writeHead(404).end();
      const info = await stat(file);
      if (!info.isFile()) return res.writeHead(404).end();
      res.setHeader('Content-Type', mime[extname(file).toLowerCase()] || 'application/octet-stream');
      res.setHeader('Accept-Ranges', 'bytes');
      const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || '');
      const start = range ? Number(range[1]) : 0;
      const end = range && range[2] ? Math.min(Number(range[2]), info.size - 1) : info.size - 1;
      if (range && (start >= info.size || start > end)) {
        return res.writeHead(416, { 'Content-Range': `bytes */${info.size}` }).end();
      }
      res.setHeader('Content-Length', end - start + 1);
      if (range) res.setHeader('Content-Range', `bytes ${start}-${end}/${info.size}`);
      res.writeHead(range ? 206 : 200);
      if (req.method === 'HEAD' || !info.size) return res.end();
      const content = createReadStream(file, { start, end });
      res.on('close', () => content.destroy());
      content.on('error', () => res.destroy());
      content.pipe(res);
    } catch {
      if (!res.headersSent) res.writeHead(404);
      res.end();
    }
  });
  await new Promise((ok, fail) => server.once('error', fail).listen(port, '127.0.0.1', ok));
  return server;
}

async function browserPath() {
  if (args.values.chrome) return args.values.chrome;
  for (const name of ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    join(process.env.LOCALAPPDATA || '', 'Google/Chrome/Application/chrome.exe')]) {
    try { await access(name, constants.X_OK); return name; } catch { /* 下一个默认路径 */ }
  }
  const result = spawnSync('npx', ['-y', 'hyperframes@0.10.14', 'browser', 'path'], { encoding: 'utf8' });
  const path = result.stdout?.trim();
  if (path) {
    try { await access(path, constants.X_OK); return path; } catch { /* 提示指定路径 */ }
  }
  throw new Error('找不到 Chrome / Chromium，请用 --chrome 指定可执行文件');
}

async function inspect(url) {
  const chrome = await browserPath();
  const profile = await mkdtemp(join(tmpdir(), 'motion-check-'));
  const browser = spawn(chrome, ['--headless', '--disable-gpu', '--no-first-run',
    '--remote-debugging-pipe', `--user-data-dir=${profile}`, 'about:blank'],
  { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
  const exit = new Promise(ok => browser.once('close', ok));
  const commands = new Map();
  let id = 0, buffer = '';
  const errors = [];
  let stopped;
  function stop(message) {
    stopped = message;
    for (const finish of commands.values()) finish({ error: { message } });
  }
  browser.on('error', error => stop(error.message));
  browser.on('exit', code => stop(`Chrome 提前退出（${code ?? '信号'}）`));
  browser.stdio[3].on('error', () => {});
  browser.stdio[4].setEncoding('utf8').on('data', chunk => {
    const messages = (buffer + chunk).split('\0');
    buffer = messages.pop();
    for (const entry of messages) {
      const message = JSON.parse(entry);
      if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.exception?.description);
      const finish = commands.get(message.id);
      if (finish) finish(message);
    }
  });
  function call(method, params = {}, sessionId) {
    if (stopped) throw Error(stopped);
    return new Promise((ok, fail) => {
      const key = ++id;
      const timer = setTimeout(() => {
        commands.delete(key);
        fail(new Error(`浏览器检查超时（${method}）`));
      }, 40_000);
      commands.set(key, message => {
        clearTimeout(timer);
        commands.delete(key);
        if (message.error) fail(new Error(message.error.message));
        else ok(message.result);
      });
      browser.stdio[3].write(JSON.stringify({ id: key, method, params, sessionId }) + '\0');
    });
  }
  try {
    const { targetId } = await call('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await call('Target.attachToTarget', { targetId, flatten: true });
    await call('Runtime.enable', {}, sessionId);
    await call('Page.navigate', { url }, sessionId);
    const result = await call('Runtime.evaluate', { awaitPromise: true, returnByValue: true,
      expression: `(async () => {
        for (let i = 0; i < 200 && !document.querySelector('#host')?.motionStage; i++) {
          await new Promise(resolve => setTimeout(resolve, 50));
        }
        const stage = document.querySelector('#host')?.motionStage;
        if (!stage) throw Error('分镜没有初始化舞台');
        const { checkStage } = await import('/motion-kits/core/check.js');
        return await checkStage(stage);
      })()`,
    }, sessionId);
    if (result.exceptionDetails || errors.length) {
      throw Error((errors.filter(Boolean).join('\n') || result.exceptionDetails?.exception?.description || '分镜脚本出错'));
    }
    return result.result.value;
  } finally {
    browser.kill();
    await exit;
    await rm(profile, { recursive: true, force: true, maxRetries: 3 });
  }
}

try {
  if (args.positionals.length !== 1) throw Error('用法：node scripts/check_motion.mjs [--serve] [--port 8791] 工程目录');
  const root = await realpath(args.positionals[0]);
  await access(join(root, 'hyperframes.json'));
  const server = await serve(root, Number(args.values.port));
  const url = `http://127.0.0.1:${server.address().port}/`;
  if (args.values.serve) {
    console.log(url + '?preview=1');
  } else {
    try {
      const report = await inspect(url);
      console.log(JSON.stringify(report, null, 2));
      if (report.issues.length) process.exitCode = 1;
    } finally {
      server.close();
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
