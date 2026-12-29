const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const write = require('../checkin/private-cache.cjs');
test('private cache replacement', () => {
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'checkin-'));
  const file = path.join(dir, 'cache');
  try {
    write(file, 'a');
    write(file, 'b');
    assert.equal(fs.readFileSync(file, 'utf8'), 'b');
    if (process.platform !== 'win32') assert.equal(fs.statSync(file).mode & 0o777, 0o600);
  } finally {
    fs.rmSync(dir, {recursive:true, force:true});
  }
});

const {spawnSync} = require('node:child_process');
test('missing credentials fail all three subtasks', () => {
  const result = spawnSync(process.execPath, ['checkin/smzdm/smzdm_all.js'], {
    env: {PATH: process.env.PATH, CHECKIN_SMZDM_SIGN_KEY:'dummy',
      CHECKIN_SMZDM_SK_KEY:'dummy', CHECKIN_SMZDM_DEVICE_SALT:'dummy'},
    timeout: 15000, encoding:'utf8'
  });
  assert.equal(result.status, 1);
  assert.match(result.stdout, /失败 3 项/);
  assert.equal((result.stdout.match(/SMZDM_COOKIE/g) || []).length, 3);
});
