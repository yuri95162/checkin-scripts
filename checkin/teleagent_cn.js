#!/usr/bin/env node
/**
 * 中国电信 TeleAgent 每日积分签到
 * 建议 cron：20 8 * * *（时区 Asia/Shanghai）
 * 备注：x-token 过期（JWT exp 约 2027-01）后从浏览器 Cookie 重取，改 CRED.x_token
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');
const crypto = require('crypto');

const NAME = 'teleagent_cn';

// 通过环境变量提供配置，见 .env.example
const CRED = (() => {
  let config;
  try { config = JSON.parse(process.env.CHECKIN_TELEAGENT_CN || 'null'); } catch {}
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    throw new Error('请在环境变量 CHECKIN_TELEAGENT_CN 中配置 JSON 对象，参见 .env.example');
  }
  return config;
})();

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

const HOST = 'https://agent.teleai.com.cn';
const API = HOST + '/superCowork/sapi';
const CLAIMABLE = ['incomplete', 'not_joined'];

async function call(p) {
  if (p.charAt(0) !== '/') throw new Error('领取地址不对：' + p.slice(0, 80));
  const url = p.indexOf('/superCowork/') === 0 ? HOST + p : API + p;
  const r = await req('GET', url, {
    accept: 'application/json',
    'content-type': 'application/json',
    'x-token': CRED.x_token,
    origin: HOST,
    referer: HOST + '/teleagent',
  }, null);
  let j = r.json;
  if (r.status === 401 || r.status === 403 || (j && String(j.code) === '4001')) throw new Error('TeleAgent 登录已过期（HTTP ' + r.status + '）');
  if (r.status >= 400 || !j) throw new Error('接口 ' + p + ' HTTP ' + r.status + ': ' + r.text.slice(0, 160));
  if (j.code !== undefined && j.code !== 200 && j.code !== 0 && j.success !== true) {
    throw new Error('接口 ' + p + '：' + (j.msg || j.message || 'code ' + j.code));
  }
  return j;
}

function dailyTask(json) {
  const list = json && json.data && Array.isArray(json.data.activity_data) ? json.data.activity_data : [];
  const t = list.filter(function (a) { return a && a.action_type === 'api' && /daily_login/.test(String(a.jump_url || '')); })[0]
    || list.filter(function (a) { return a && a.action_type === 'api'; })[0];
  if (!t) return null;
  const m = /(\d+)\s*积分/.exec(String(t.activity_title || '').replace(/<[^>]*>/g, ''));
  return { url: String(t.jump_url || ''), status: String(t.action_status || ''), points: m ? Number(m[1]) : 0 };
}

async function balance() {
  const j = await call('/user/portal/companyStore/userCenter').catch(function () { return null; });
  const n = Number(j && j.data && j.data.current_points_balance);
  return Number.isFinite(n) ? '，余额 ' + n + ' 积分' : '';
}

async function main() {
  const before = dailyTask(await call('/user/portal/companyStore/v3/checkDayTask?theme=light'));
  if (!before) return done('今天没有每日积分活动' + await balance());
  if (before.status === 'completed') return done('今天已经领过了' + await balance());
  if (CLAIMABLE.indexOf(before.status) < 0 || !before.url) return done('现在不可领（状态 ' + (before.status || '未知') + '）' + await balance());
  await call(before.url);
  const after = dailyTask(await call('/user/portal/companyStore/v3/checkDayTask?theme=light'));
  if (after && after.status === 'completed') return done('领取成功' + (before.points ? '，+' + before.points + ' 积分' : '') + await balance());
  fail('已点领取，但状态还没变成已领，稍后再确认');
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
