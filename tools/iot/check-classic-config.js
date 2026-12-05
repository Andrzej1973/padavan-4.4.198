'use strict';
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const ids = {};
['on','off','message','write-message','refresh','ram','enabled','ssid','gateway','mask','first','last','action','password'].forEach(name => {
    ids['iot-' + name] = {value: name === 'action' ? 'keep' : '', checked: false, disabled: false, textContent: ''};
});
ids.commit_btn = {};
const calls = [], timers = [];
const window = {confirm: () => true, document: {getElementById: id => ids[id]}, jQuery: {ajax: call => calls.push(call)}, setTimeout: fn => timers.push(fn)};
let now = 1000;
vm.runInNewContext(fs.readFileSync(__dirname + '/classic-config.js', 'utf8'), {window, Error, Date: {now: () => now}});
window.wrIotConfig.init();
assert(ids['iot-ram'].disabled && !ids['iot-refresh'].disabled);
function load(configured = true, enabled = false, flash = false, resume = false) {
    if (flash) ids.commit_btn.onclick(); else if (!resume) ids['iot-refresh'].onclick();
    const token = calls.shift(); assert.strictEqual(token.url, '/wr_iot_token.cgi');
    token.success({token: 'a'.repeat(32)});
    const view = calls.shift(); assert.strictEqual(view.type, 'POST'); assert.strictEqual(view.url, '/wr_iot_view.cgi');
    view.success({revision: 'b'.repeat(32), configured, enabled, key_present: configured,
        ssid: configured ? '<IoT>' : '', gateway: configured ? '192.168.50.1' : '', mask: configured ? '255.255.255.0' : '', first: configured ? '192.168.50.20' : '', last: configured ? '192.168.50.200' : ''});
}
load(); assert.strictEqual(ids['iot-ssid'].value, '<IoT>');
assert(ids['iot-password'].disabled && !ids['iot-ram'].disabled);
ids['iot-password'].value = 'unwanted';
ids['iot-ssid'].value = 'Unsaved draft';
load(true, true, true);
const save = calls.shift(); assert.strictEqual(save.url, '/wr_iot_edit_save.cgi');
assert.strictEqual(save.data.wr_iot_request_psk, '');
assert.strictEqual(save.data.wr_iot_request_ssid, '<IoT>');
assert.strictEqual(save.data.wr_iot_request_enable, '1');
assert.strictEqual(save.data.key_action, 'keep'); assert.strictEqual(save.data.revision, 'b'.repeat(32));
ids.commit_btn.onclick(); assert.strictEqual(calls.length, 0);
save.success({accepted: true, id: 'c'.repeat(32)});
const poll = calls.shift(); assert.strictEqual(poll.url, '/wr_iot_result.cgi');
poll.success({id: 'c'.repeat(32), state: 'queued'}); assert.strictEqual(timers.length, 1);
timers.shift()(); calls.shift().success({id: 'c'.repeat(32), state: 'saved_in_flash'});
assert(ids['iot-ram'].disabled && !ids['iot-refresh'].disabled && ids['iot-message'].textContent.includes('flash'));
assert.strictEqual(ids['iot-password'].value, 'unwanted');
load(false); assert.strictEqual(ids['iot-action'].value, 'replace'); assert(!ids['iot-password'].disabled);
ids['iot-password'].value = 'new-password';ids['iot-ram'].onclick();
assert(ids['iot-write-message'].textContent.includes('Передавання'));
const ram = calls.shift(); assert.strictEqual(ram.url, '/wr_iot_edit_ram.cgi');assert.strictEqual(ram.data.wr_iot_request_psk, 'new-password');
ram.error();assert.strictEqual(calls.length, 0);assert(ids['iot-write-message'].textContent.includes('не підтверджено'));assert(ids['iot-ram'].disabled);assert.strictEqual(ram.data.wr_iot_request_psk, '');
load();
ids['iot-enabled'].checked = true;
ids['iot-ram'].onclick();
const enabledRam = calls.shift();
assert.strictEqual(enabledRam.data.wr_iot_request_enable, '1');
enabledRam.success({accepted: true, id: 'f'.repeat(32)});
calls.shift().success({id: 'f'.repeat(32), state: 'stored_in_ram'});
assert(ids['iot-write-message'].textContent.includes('Збережено в RAM'));
load(true, true);
assert(ids['iot-enabled'].checked);
for (const [error, message] of [
    ['invalid_request', 'відхилив'],
    ['unavailable_or_busy', 'зайнята або недоступна']
]) {
    load();
    ids['iot-ram'].onclick();
    calls.shift().success({error});
    assert(ids['iot-write-message'].textContent.includes(message));
    assert.strictEqual(calls.length, 0);
}
load();ids['iot-ram'].onclick();const auto = calls.shift();assert.strictEqual(auto.url, '/wr_iot_edit_ram.cgi');
auto.success({accepted: true, id: 'd'.repeat(32)});
calls.shift().success({id: 'd'.repeat(32), state: 'recovery_required'});
assert.strictEqual(calls.length, 0);assert.strictEqual(timers.length, 0);assert(ids['iot-message'].textContent.includes('не повторюється'));
load();ids['iot-refresh'].onclick();calls.shift().success({token: 'bad'});
assert(ids['iot-ram'].disabled && !ids['iot-refresh'].disabled);
load();
ids['iot-ssid'].value = 'Draft retained';
now += 110000;
ids['iot-ram'].onclick();
load(true, false, false, true);
const renewed = calls.shift();
assert.strictEqual(renewed.url, '/wr_iot_edit_ram.cgi');
assert.strictEqual(renewed.data.wr_iot_request_ssid, 'Draft retained');
renewed.error();
load();now--;
ids['iot-ram'].onclick();
load(true, true, false, true);
assert.strictEqual(calls.length, 0);
assert(ids['iot-write-message'].textContent.includes('змінився'));
load();ids['iot-ssid'].value='Unsaved draft';ids['iot-action'].value='replace';ids['iot-password'].value='draft-password';
ids['iot-on'].onclick();const on=calls.shift();assert.strictEqual(on.url,'/wr_iot_edit_runtime.cgi');
assert.strictEqual(on.data.wr_iot_request_enable,'1');assert.strictEqual(on.data.wr_iot_request_ssid,'<IoT>');
assert.strictEqual(on.data.key_action,'keep');assert.strictEqual(on.data.wr_iot_request_psk,'');
on.success({accepted:true,id:'e'.repeat(32)});calls.shift().success({id:'e'.repeat(32),state:'applied'});
assert(ids['iot-on'].disabled && ids['iot-message'].textContent.includes('виконано'));
load();ids['iot-off'].onclick();const off=calls.shift();assert.strictEqual(off.data.wr_iot_request_enable,'0');
off.success({accepted:true,id:'f'.repeat(32)});calls.shift().success({id:'f'.repeat(32),state:'stored_in_ram'});
assert(ids['iot-message'].textContent.includes('не повторюється'));
load(false);assert(ids['iot-on'].disabled&&ids['iot-off'].disabled);
console.log('PASS Classic config DOM: explicit reads, text/value rendering, KEEP/REPLACE, RAM, flash and runtime paths, queue/result distinction, one-shot submit, no retry after uncertainty, secret field clearing; simulated network only');
