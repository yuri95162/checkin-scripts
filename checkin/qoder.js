#!/usr/bin/env node
/**
 * Qoder 每日签到 · 领取每日赠送积分（支持多个账号）
 * 建议 cron：10 10 * * *（时区 Asia/Shanghai）
 * 备注：每天 10:00 后活动才开放，cron 别早于 10:05
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');
const crypto = require('crypto');

const NAME = process.env.CHECKIN_ACCOUNT_LABEL || 'qoder';

// 通过环境变量提供配置，见 .env.example
function loadAccounts() {
  const raw = process.env.CHECKIN_QODER || '';
  let config;
  try { config = raw ? JSON.parse(raw) : null; } catch { throw new Error('CHECKIN_QODER 不是有效 JSON'); }
  // 兼容旧版 CHECKIN_QODER_2 / _3 配置。
  if (!Array.isArray(config)) {
    const accounts = config && typeof config === 'object' ? [config] : [];
    for (const key of ['CHECKIN_QODER_2', 'CHECKIN_QODER_3']) {
      if (!process.env[key]) continue;
      try { accounts.push(JSON.parse(process.env[key])); }
      catch { throw new Error(key + ' 不是有效 JSON'); }
    }
    if (accounts.length) config = accounts;
  }
  if (Array.isArray(config)) {
    if (!config.length || config.length > 50 || config.some(x => !x || typeof x !== 'object' || Array.isArray(x))) {
      throw new Error('CHECKIN_QODER 应是 1 至 50 个 JSON 账号对象');
    }
    const { spawnSync } = require('child_process');
    let failed = false;
    for (let i = 0; i < config.length; i++) {
      const account = config[i];
      const label = String(account.name || ('账号' + (i + 1)));
      console.log('===== ' + label + ' =====');
      const child = spawnSync(process.execPath, [__filename], {
        env: { ...process.env, CHECKIN_QODER: JSON.stringify(account), CHECKIN_ACCOUNT_LABEL: label },
        stdio: 'inherit'
      });
      if (child.error || child.status !== 0) failed = true;
    }
    process.exit(failed ? 1 : 0);
  }
  if (!config || typeof config !== 'object') throw new Error('CHECKIN_QODER 未配置账号');
  return config;
}
const CRED = loadAccounts();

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

// ===== 签到 =====

const REGIONS = { cn: 'https://openapi.qoder.com.cn', intl: 'https://openapi.qoder.sh' };
const BASE = REGIONS[CRED.region] || REGIONS.cn;

async function call(url, init) {
  const r = await req(init.method || 'GET', url, init.headers, init.body || null);
  return { status: r.status, json: r.json || {} };
}

async function exchangePat() {
  const r = await call(BASE + '/api/v1/jobToken/exchange', {
    method: 'POST',
    headers: {
      accept: 'application/json',
      'content-type': 'application/json',
      'cosy-clienttype': '5',
      'cosy-version': '1.0.1',
      'user-agent': 'Qoder',
    },
    body: JSON.stringify({ personal_token: CRED.pat }),
  });
  const token = typeof r.json.token === 'string' ? r.json.token : '';
  if (r.status >= 400 || !token) throw new Error('Qoder 个人访问令牌无效或已过期（HTTP ' + r.status + '）');
  return token;
}

function epoch(v) {
  if (typeof v === 'number' && isFinite(v) && v > 0) return v >= 1e12 ? v : v * 1000;
  if (typeof v === 'string' && v) { const t = Date.parse(v); return isNaN(t) ? undefined : t; }
  return undefined;
}

function claimable(payload, now) {
  const list = (payload && payload.campaigns) || (payload && payload.data && payload.data.campaigns);
  if (!Array.isArray(list)) return null;
  for (let i = 0; i < list.length; i++) {
    const c = list[i];
    if (!c || c.actionType !== 'CLAIM_BENEFIT') continue;
    const start = epoch(c.startAt !== undefined ? c.startAt : c.beginAt);
    const end = epoch(c.endAt);
    if (start !== undefined && now < start) continue;
    if (end !== undefined && now > end) continue;
    return c;
  }
  return null;
}

async function main() {
  const token = await exchangePat();
  const h = { accept: 'application/json', authorization: 'Bearer ' + token, 'cosy-clienttype': '10', 'user-agent': 'Qoder' };
  const list = await call(BASE + '/sash/api/v1/me/campaigns', { headers: h });
  if (list.status === 401 || list.status === 403) throw new Error('Qoder 登录无效（HTTP ' + list.status + '）');
  if (list.status >= 400) throw new Error('Qoder 活动列表 HTTP ' + list.status);
  const campaign = claimable(list.json, Date.now());
  if (!campaign) return done('现在没有可领取的签到活动（每天 10:00 后开放）');
  if (campaign.claimStatus === 'CLAIMED') return done('今天已经领过了');
  const id = encodeURIComponent(String(campaign.campaignId !== undefined ? campaign.campaignId : campaign.id));
  const claim = await call(BASE + '/sash/api/v1/me/campaigns/' + id + '/claim', {
    method: 'POST',
    headers: Object.assign({}, h, { 'content-type': 'application/json' }),
    body: '{}',
  });
  if (claim.status >= 400) throw new Error('领取失败（HTTP ' + claim.status + '）：' + String(claim.json.message || '').slice(0, 120));
  const body = claim.json && typeof claim.json.data === 'object' && claim.json.data !== null ? claim.json.data : claim.json;
  if (body.replayed === true) return done('今天已经领过了');
  if (body.status !== 'CLAIMED' && body.success !== true) return fail('领取返回异常 ' + JSON.stringify(claim.json).slice(0, 160));
  const amount = Number((claim.json.data && claim.json.data.benefit && claim.json.data.benefit.amount)
    || (claim.json.benefit && claim.json.benefit.amount)
    || (campaign.benefit && campaign.benefit.amount));
  done('领取成功' + (isFinite(amount) && amount > 0 ? '，+' + amount : ''));
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
