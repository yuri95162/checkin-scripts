#!/usr/bin/env node
/**
 * WorkBuddy 每日签到（国内版 · 账号）
 * 建议 cron：8 8 * * *（时区 Asia/Shanghai）
 * 依赖：无（只用 Node 内置模块，Node >= 16 即可，青龙直接跑）
 */
'use strict';

const https = require('https');
const crypto = require('crypto');

const NAME = 'workbuddy_cn';

// 通过环境变量提供配置，见 .env.example
const CRED = (() => {
  let config;
  try { config = JSON.parse(process.env.CHECKIN_WORKBUDDY_CN || 'null'); } catch {}
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    throw new Error('请在环境变量 CHECKIN_WORKBUDDY_CN 中配置 JSON 对象，参见 .env.example');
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

async function reportActive(headers, base) {
  const cid = crypto.randomUUID();
  const now = Date.now();
  const ev = [{
    eventCode: 'chat_request_send',
    timestamp: now,
    reportDelay: 0,
    mode: 'craft',
    conversationId: cid,
    requestId: cid,
    inputLength: 12,
    requestModelId: 'deepseek-v4-flash',
    requestModelName: 'DeepSeek V4 Flash',
    isPlan: false,
    isAutoExecuteTerminal: false,
    isAutoModify: false,
    codebaseEnable: false,
    maxToken: 0,
    maxSteps: 0,
    temperature: 0,
    maxRetries: 0,
    mentionContexts: [],
    knowledgeId: [],
    knowledgeName: [],
    codebaseId: '',
    mentionContextCount: 0,
    command: '',
    expertId: '',
    skillCount: 0,
    totalCount: 0,
    fileUri: '',
    presentAt: now,
    traceId: '',
    rootRequestId: cid,
    parentConversationId: cid,
    agentName: 'default',
    agentType: 'conversation',
    userId: CRED.uid,
  }];
  const repHeaders = Object.assign({}, headers, {
    'User-Agent': 'CLI/2.63.2 CodeBuddy/2.63.2',
    'X-Domain': 'copilot.tencent.com',
    'X-Product': 'SaaS',
    'X-Requested-With': 'XMLHttpRequest',
  });
  const rr = await req('POST', base + '/v2/report', repHeaders, JSON.stringify(ev));
  const rj = rr.json && typeof rr.json === 'object' ? rr.json : {};
  if (rr.status >= 400 || Number(rj.code) !== 0) {
    throw new Error('HTTP ' + rr.status + ' ' + (rj.msg || rr.text.slice(0, 120)));
  }
}

async function main() {
  const intl = /workbuddy\.ai$/i.test(String(CRED.domain || ''));
  const base = intl ? 'https://www.workbuddy.ai' : 'https://www.codebuddy.cn';
  const headers = {
    Authorization: 'Bearer ' + CRED.accessToken,
    Accept: 'application/json',
    'Content-Type': 'application/json',
  };
  if (CRED.uid) headers['X-User-Id'] = CRED.uid;
  if (CRED.domain) headers['X-Domain'] = CRED.domain;
  if (intl) {
    // 国际版缺这几个头只回 401 HTML
    headers['X-Domain'] = 'www.workbuddy.ai';
    headers['X-Product'] = 'SaaS';
    headers['X-Product-Code'] = 'workbuddy';
    headers['User-Agent'] = 'WorkBuddy/5.5.2 WorkBuddy AI/5.5.2 CLI/5.5.2';
  }
  const r = await req('POST', base + '/v2/billing/meter/daily-checkin', headers, '{}');
  const env = r.json && typeof r.json === 'object' ? r.json : {};
  const code = Number(env.code);
  const msg = String(env.msg || env.message || '');
  let checkinMsg = '';
  if (msg.indexOf('已签到') >= 0 || code === 10001 || code === 1001) checkinMsg = '今天已经签过了';
  else if (code === 1002) checkinMsg = '当前无领取资格';
  else if (code === 1003) checkinMsg = '活动已结束';
  else if (r.status >= 400 || (env.code !== undefined && code !== 0)) {
    return fail('签到失败 HTTP ' + r.status + ' ' + (msg || r.text.slice(0, 160)));
  } else {
    const d = env.data && typeof env.data === 'object' ? env.data : {};
    checkinMsg = '签到成功' + (typeof d.credit === 'number' ? '，+' + d.credit + ' 积分' : '');
  }
  done(checkinMsg);
  if (!intl) {
    try {
      await reportActive(headers, base);
      done('活跃打点成功');
    } catch (e) {
      console.warn('[' + NAME + '] ⚠️ 活跃打点失败（不影响签到）: ' + ((e && e.message) || String(e)));
    }
  }
}

main().catch(function (e) { fail((e && e.message) || String(e)); });
