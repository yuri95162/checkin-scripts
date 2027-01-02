#!/usr/bin/env node
/*
 * 什么值得买合并任务：依次执行 签到 → 每日任务
 * 三个子脚本保持独立，本脚本只负责顺序调度和汇总退出码
 * 注：转盘抽奖活动已过期（2027-01 起接口返回“抽奖活动已过期”），已从调度中移除；
 *     smzdm_lottery.js 保留备用，日后若有新抽奖活动可在 scripts 中加回。
 */
'use strict';

const { spawnSync } = require('child_process');
const path = require('path');

const scripts = [
  ['签到', 'smzdm_checkin.js'],
  ['每日任务', 'smzdm_task.js'],
];

let failed = 0;
for (const [label, file] of scripts) {
  console.log(`\n========== 什么值得买：${label} ==========`);
  const r = spawnSync(process.execPath, [path.join(__dirname, file)], {
    cwd: __dirname,
    stdio: 'inherit',
    env: process.env,
  });
  if (r.error) {
    console.error(`[${label}] 启动失败: ${r.error.message}`);
    failed++;
  } else if (r.status !== 0) {
    console.error(`[${label}] 退出码 ${r.status}`);
    failed++;
  }
}

console.log(`\n========== 什么值得买：全部完成，失败 ${failed} 项 ==========`);
process.exit(failed ? 1 : 0);
