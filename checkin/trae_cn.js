#!/usr/bin/env node
/**
 * Trae（国内版）每日签到 · checkin_credits
 * 建议 cron：21 10 * * *（时区 Asia/Shanghai）
 * 已支持：access token 临近过期或签到 401 时，用 refreshToken + 设备私钥走
 *         /trae/api/v3/oauth/ExchangeToken 自动续期，新令牌写入 .trae_token.json
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const NAME = 'trae_cn';

// 通过环境变量提供配置，见 .env.example
const CRED = (() => {
  let config;
  try { config = JSON.parse(process.env.CHECKIN_TRAE_CN || 'null'); } catch {}
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    throw new Error('请在环境变量 CHECKIN_TRAE_CN 中配置 JSON 对象，参见 .env.example');
  }
  return config;
})();

const API = 'https://api.trae.cn';
const EXCHANGE_PATH = '/trae/api/v3/oauth/ExchangeToken';
const CLIENT_ID = CRED.clientId;
const APP_VERSION = CRED.appVersion || '3.4.45';
const writeCache = require('./private-cache.cjs');
const CACHE_FILE = path.join(process.env.CHECKIN_STATE_DIR || __dirname, '.trae_token.json');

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
function fmt(ms) { return ms ? new Date(ms).toLocaleString('zh-CN', { hour12: false }) : '未知'; }

// ===== 令牌缓存与自动续期 =====
function baseState() {
  return {
    token: CRED.token,
    refreshToken: CRED.refreshToken,
    expiresAtMs: Number(CRED.expiresAtMs) || 0,
    refreshExpiresAtMs: Number(CRED.refreshExpiresAtMs) || 0,
  };
}

function loadState() {
  const st = baseState();
  try {
    const c = JSON.parse(fs.readFileSync(CACHE_FILE, 'utf8'));
    if (c && c.token) {
      st.token = c.token;
      if (c.refreshToken) st.refreshToken = c.refreshToken;
      if (c.expiresAtMs) st.expiresAtMs = Number(c.expiresAtMs) || 0;
      if (c.refreshExpiresAtMs) st.refreshExpiresAtMs = Number(c.refreshExpiresAtMs) || 0;
    }
  } catch (e) {}
  return st;
}

function saveState(st) {
  try {
    writeCache(CACHE_FILE, JSON.stringify({
      token: st.token,
      refreshToken: st.refreshToken,
      expiresAtMs: st.expiresAtMs,
      refreshExpiresAtMs: st.refreshExpiresAtMs,
    }));
  } catch (e) { console.warn('[' + NAME + '] ⚠️ 写入令牌缓存失败: ' + e.message); }
}

async function exchange(st) {
  if (!st.refreshToken || !CRED.deviceKeyPem) throw new Error('缺少 refreshToken 或设备私钥，无法续期');
  const ts = Math.floor(Date.now() / 1000);
  const nonce = crypto.randomBytes(16).toString('hex');
  const canonical = ['POST', EXCHANGE_PATH, CLIENT_ID, st.refreshToken, String(ts), nonce].join('\n');
  const signature = crypto.sign('sha256', Buffer.from(canonical, 'utf8'), CRED.deviceKeyPem).toString('base64');
  const body = {
    ClientID: CLIENT_ID,
    ClientSecret: '',
    RefreshToken: st.refreshToken,
    DeviceInfo: {
      DeviceID: CRED.deviceId,
      MachineID: CRED.machineId || '',
      PlatformCode: 'IDE_PC',
      DeviceType: 'PC',
      DeviceName: 'Administrator',
      DeviceModel: '',
      ClientVersion: APP_VERSION,
      DevicePublicKey: CRED.devicePubPem,
      DeviceBrand: '',
      DeviceCPU: '',
      OSInfo: 'Windows',
      OSVersion: '10.0.19045',
    },
    DeviceProof: { Signature: signature, Timestamp: ts, Nonce: nonce },
    IDEVersion: APP_VERSION,
  };
  const r = await req('POST', API + EXCHANGE_PATH, {
    'Content-Type': 'application/json',
    'x-cloudide-token': st.token || '',
  }, JSON.stringify(body));
  const res = (r.json && r.json.Result) || {};
  if (r.status >= 400 || !res.Token) {
    const err = r.json && r.json.ResponseMetadata && r.json.ResponseMetadata.Error;
    throw new Error('续期失败 HTTP ' + r.status + ' ' + ((err && (err.Code + ' ' + err.Message)) || r.text.slice(0, 140)));
  }
  const next = {
    token: res.Token,
    refreshToken: res.RefreshToken || st.refreshToken,
    expiresAtMs: Number(res.TokenExpireAt) || 0,
    refreshExpiresAtMs: Number(res.RefreshExpireAt) || st.refreshExpiresAtMs,
  };
  saveState(next);
  done('已自动续期 token，新到期 ' + fmt(next.expiresAtMs));
  return next;
}

// ===== 签到 =====
function headers(token) {
  const h = {
    authorization: 'Cloud-IDE-JWT ' + token,
    'content-type': 'application/json',
    'user-agent': 'VSCode 1.107.1 (TRAE SOLO CN)',
    'x-user-region': 'CN',
    'package-type': 'stable_cn',
    'x-lscbd-aid': '787976',
    'x-lscbd-platform': 'windows',
    'app-version': '0.1.51',
    accept: '*/*',
    'x-request-id': crypto.randomUUID().replace(/-/g, ''),
    'x-device-brand': 'To be filled by O.E.M.',
    'x-device-type': 'windows',
    'x-lgw-req-sdk-type': '3',
  };
  if (CRED.deviceId) h['x-device-id'] = CRED.deviceId;
  return h;
}

async function call(p, token) {
  const r = await req('POST', API + p, headers(token), '{}');
  if (r.status === 401 || r.status === 403) {
    const e = new Error('Trae 登录无效或已过期（HTTP ' + r.status + '）');
    e.auth = true;
    throw e;
  }
  if (r.status >= 400) throw new Error('Trae HTTP ' + r.status + ': ' + r.text.slice(0, 160));
  const j = r.json || {};
  if (j.code === 401 || j.code === 403 || j.code === 1001) {
    const e = new Error('Trae 鉴权失败 code ' + j.code + ' ' + (j.message || ''));
    e.auth = true;
    throw e;
  }
  return j;
}

async function runWithToken(token) {
  const st = await call('/trae/api/v2/ug/checkin_credits/status', token);
  if (st.code && st.code !== 0) throw new Error('查询签到状态失败 code ' + st.code + ' ' + (st.message || ''));
  const d = st.data && typeof st.data === 'object' ? st.data : st;
  const credits = (typeof d.credits === 'number' ? d.credits : 0) + (typeof d.extra_credits === 'number' ? d.extra_credits : 0);
  if (d.checked_in === true) return done('今天已经签过了');
  const c = await call('/trae/api/v2/ug/checkin_credits/claim', token);
  if (c.code !== undefined && c.code !== 0) throw new Error('签到失败 code ' + c.code + ' ' + (c.message || ''));
  done('签到成功' + (credits ? '，+' + credits : ''));
}

async function main() {
  let st = loadState();
  if (st.refreshExpiresAtMs && st.refreshExpiresAtMs - Date.now() < 30 * 86400 * 1000) {
    console.warn('[' + NAME + '] ⚠️ refreshToken 将在 ' + fmt(st.refreshExpiresAtMs) + ' 过期，建议届时重新登录 Trae CN');
  }
  if (!st.token || (st.expiresAtMs && Date.now() >= st.expiresAtMs - 48 * 3600 * 1000)) {
    try { st = await exchange(st); }
    catch (e) { console.warn('[' + NAME + '] ⚠️ ' + e.message + '（沿用现有 token 尝试签到）'); }
  }
  try {
    await runWithToken(st.token);
  } catch (e) {
    if (!e.auth) throw e;
    console.warn('[' + NAME + '] ⚠️ 当前 token 已失效，尝试续期后重试');
    st = await exchange(st);
    await runWithToken(st.token);
  }
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
