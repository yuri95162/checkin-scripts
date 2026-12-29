#!/usr/bin/env node
/**
 * MiniMax Code 每日签到（国内版 agent.minimax.cn）
 * 建议 cron：27 10 * * *（时区 Asia/Shanghai）
 * 备注：「今天」按 timezone_id 算，脚本固定传 Asia/Shanghai
 * 已支持：accessToken 临近过期或签到 401 时，用 refreshToken 走 OAuth 自动续期，
 *         新令牌写入同目录 .minimax_token.json（refreshToken 一次性轮换）
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');
const fs = require('fs');
const path = require('path');

const NAME = 'minimax_cn';

// 通过环境变量提供配置，见 .env.example
const CRED = (() => {
  let config;
  try { config = JSON.parse(process.env.CHECKIN_MINIMAX_CN || 'null'); } catch {}
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    throw new Error('请在环境变量 CHECKIN_MINIMAX_CN 中配置 JSON 对象，参见 .env.example');
  }
  return config;
})();

const writeCache = require('./private-cache.cjs');
const CACHE_FILE = path.join(process.env.CHECKIN_STATE_DIR || __dirname, '.minimax_token.json');
const TOKEN_URL = 'https://account.minimax.cn/oauth2/token';

// ===== 极简 https 客户端（无第三方依赖） =====
function req(method, url, headers, body) {
  return new Promise(function (resolve, reject) {
    const u = new URL(url);
    const data = body == null ? null : (typeof body === 'string' ? body : JSON.stringify(body));
    const h = Object.assign({}, headers);
    if (data != null) h['Content-Length'] = Buffer.byteLength(data);
    const r = https.request({ method: method, hostname: u.hostname, port: u.port || 443, path: u.pathname + u.search, headers: h }, function (res) {
      const chunks = [];
      res.on('data', function (c) { chunks.push(c); });
      res.on('end', function () {
        const text = Buffer.concat(chunks).toString('utf8');
        let json = null;
        try { json = text ? JSON.parse(text) : null; } catch (e) { json = null; }
        resolve({ status: res.statusCode, text: text, json: json });
      });
    });
    r.on('error', reject);
    r.setTimeout(20000, function () { r.destroy(new Error('请求超时（20s）')); });
    if (data != null) r.write(data);
    r.end();
  });
}

function done(msg) { console.log('[' + NAME + '] ✅ ' + msg); }
function fail(msg) { console.error('[' + NAME + '] ❌ ' + msg); process.exitCode = 1; }

// ===== 令牌缓存与 OAuth 续期 =====
function loadState() {
  const base = { accessToken: CRED.accessToken, refreshToken: CRED.refreshToken, expiresAtMs: Number(CRED.expiresAtMs) || 0 };
  try {
    const c = JSON.parse(fs.readFileSync(CACHE_FILE, 'utf8'));
    if (c && c.accessToken && c.refreshToken) {
      return { accessToken: c.accessToken, refreshToken: c.refreshToken, expiresAtMs: Number(c.expiresAtMs) || 0 };
    }
  } catch (e) {}
  return base;
}

function saveState(st) {
  try { writeCache(CACHE_FILE, JSON.stringify(st)); }
  catch (e) { console.warn('[' + NAME + '] ⚠️ 写入令牌缓存失败: ' + e.message); }
}

async function refreshToken(st) {
  const form = new URLSearchParams({
    grant_type: 'refresh_token',
    refresh_token: st.refreshToken,
    client_id: 'mcode-public',
    scope: 'agent.default',
    audience: 'agent-backend',
  }).toString();
  const r = await req('POST', TOKEN_URL, {
    'Content-Type': 'application/x-www-form-urlencoded',
    Accept: 'application/json',
    'User-Agent': 'MiniMaxCode/3.1.30',
  }, form);
  const j = r.json || {};
  if (r.status >= 400 || !j.access_token || !j.refresh_token) {
    throw new Error('续期失败 HTTP ' + r.status + ' ' + (j.error || r.text.slice(0, 120)));
  }
  const next = {
    accessToken: j.access_token,
    refreshToken: j.refresh_token,
    expiresAtMs: Date.now() + Number(j.expires_in || 43200) * 1000,
  };
  saveState(next);
  done('已自动续期 token，新到期 ' + new Date(next.expiresAtMs).toLocaleString('zh-CN', { hour12: false }));
  return next;
}

// ===== 签到 =====
const TZ = CRED.timeZone || 'Asia/Shanghai';
const ORIGIN = CRED.origin || 'https://agent.minimax.cn';

function headers(token) {
  return {
    accept: 'application/json',
    'user-agent': 'MiniMaxCode',
    'x-mavis-desktop-channel': 'desktop',
    authorization: 'Bearer ' + token,
  };
}

async function call(method, url, token, extra) {
  const h = Object.assign(headers(token), extra || {});
  const r = await req(method, url, h, method === 'POST' ? '{}' : null);
  if (r.status === 401 || r.status === 403) {
    const e = new Error('AUTH');
    e.auth = true;
    throw e;
  }
  if (r.status >= 400) throw new Error('签到接口 HTTP ' + r.status + ': ' + r.text.slice(0, 200));
  const j = r.json || {};
  const base = j.base_resp || {};
  const code = typeof base.status_code === 'number' ? base.status_code : 0;
  if (code !== 0) throw new Error((base.status_msg || '签到接口报错') + '（' + code + '）');
  if (!j.data || typeof j.data !== 'object') throw new Error('签到接口没有返回 data');
  return j.data;
}

async function runWithToken(token) {
  const q = '?timezone_id=' + encodeURIComponent(TZ);
  const data = await call('GET', ORIGIN + '/minimax-cloud/api/v1/signin/status' + q, token);
  const days = Array.isArray(data.days) ? data.days : [];
  const today = days.filter(function (d) { return d && d.is_today; })[0] || null;
  if (!today) return fail('签到面板里没有「今天」');
  const status = Number(today.status);
  if (status === 3) return done('今天已经签过了');
  if (status !== 2) return done('今天不可领（状态 ' + status + '）');
  const cdata = await call('POST', ORIGIN + '/minimax-cloud/api/v1/signin/claim' + q, token, { 'content-type': 'application/json' });
  const result = Number(cdata.claim_result);
  if (result === 2) return done('今天已经签过了');
  if (result !== 1) return fail('领取返回异常 ' + JSON.stringify(cdata).slice(0, 160));
  const pts = (Number(today.points) || 0) + (Number(today.bonus_points) || 0);
  done('签到成功' + (pts ? '，+' + pts + ' 积分' : ''));
}

async function main() {
  let st = loadState();
  if (st.expiresAtMs && Date.now() >= st.expiresAtMs - 3600 * 1000) {
    try { st = await refreshToken(st); }
    catch (e) { console.warn('[' + NAME + '] ⚠️ ' + e.message + '（沿用现有 token 尝试签到）'); }
  }
  try {
    await runWithToken(st.accessToken);
  } catch (e) {
    if (!e.auth) throw e;
    console.warn('[' + NAME + '] ⚠️ 当前 token 已失效，尝试续期后重试');
    st = await refreshToken(st);
    await runWithToken(st.accessToken);
  }
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
