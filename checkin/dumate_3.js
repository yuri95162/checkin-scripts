#!/usr/bin/env node
/**
 * 百度 DuMate（搭子）每日签到 —— 每日登录奖励 200 积分
 * 建议 cron：26 8 * * *（时区 Asia/Shanghai，签到按北京自然日）
 * 备注：请求缺 X-Dumate-Pc-Version / X-Dumate-Brand / X-Dumate-Brand-Version /
 *       X-Dumate-Device-Version 这几个头时，服务端会回 410105「您当前版本无法参加此活动」；
 *       claim 的 body 要带 riskContext。两点都是实测出来的，别删。
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');

const NAME = 'dumate_3';

// 通过环境变量提供配置，见 .env.example
const CRED = (() => {
  let config;
  try { config = JSON.parse(process.env.CHECKIN_DUMATE_3 || 'null'); } catch {}
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    throw new Error('请在环境变量 CHECKIN_DUMATE_3 中配置 JSON 对象，参见 .env.example');
  }
  return config;
})();

const HOST = 'https://console.bce.baidu.com';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) DuMate/' + CRED.pcVersion + ' Chrome/150.0.7871.114 Electron/43.1.1 Safari/537.36';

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

// ===== 请求 =====

function headers() {
  return {
    accept: 'application/json',
    'content-type': 'application/json',
    'x-dumate-client-type': 'web',
    'x-dumate-pc-version': CRED.pcVersion,
    'x-dumate-brand': CRED.brand,
    'x-dumate-brand-version': CRED.brandVersion,
    'x-dumate-device-version': CRED.deviceVersion,
    origin: HOST,
    referer: HOST + '/',
    'user-agent': UA,
    cookie: CRED.cookie,
    csrftoken: CRED.csrf
  };
}

async function call(method, p, body) {
  const r = await req(method, HOST + p, headers(), method === 'POST' ? (body === undefined ? '{}' : body) : null);
  let j = r.json;
  if (!j) throw new Error('接口返回 HTTP ' + r.status + '：' + r.text.slice(0, 200));
  if (j.success === false) {
    const msg = typeof j.message === 'string' ? j.message : (j.message && (j.message.global || Object.values(j.message)[0])) || '未知错误';
    const err = new Error(msg + '（code ' + j.code + '）');
    err.code = j.code;
    throw err;
  }
  return j;
}

async function status() {
  const j = await call('GET', '/api/dumate/points/loginBonusInfo');
  const r = j.result || {};
  return {
    issued: Boolean(r.hasIssued),
    totalPoints: Number(r.totalPoints) || 0,
    totalTimes: Number(r.totalTimes) || 0,
    days: Array.isArray(r.signInDays) ? r.signInDays : []
  };
}

async function main() {
  const before = await status();
  const today = new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 10);
  if (before.issued) return done('今天已经签过了（累计 ' + before.totalPoints + ' 积分，已签 ' + before.totalTimes + ' 天）');
  await call('POST', '/api/dumate/points/loginBonus', JSON.stringify({ riskContext: {} }));
  const after = await status().catch(function () { return null; });
  const gained = after ? Math.max(0, after.totalPoints - before.totalPoints) : 0;
  if (after && after.days.indexOf(today) < 0) return fail('领取接口返回成功，但签到表里没有今天，稍后重试');
  done('签到成功' + (gained ? '，+' + gained + ' 积分' : '') + (after ? '（累计 ' + after.totalPoints + '）' : ''));
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
