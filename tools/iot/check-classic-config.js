'use strict';
// Classic IoT page: Apply stores settings in RAM and switches the network now
// (like Guest Wi-Fi); Commit saves the profile to flash. Simulated network only.
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const FIELDS = {ssid: '<IoT>', gateway: '192.168.50.1', mask: '255.255.255.0', first: '192.168.50.20', last: '192.168.50.200'};
function page(runtime) {
    const ids = {};
    ['settings','message','write-message','ram','delete','enabled','ssid','gateway','mask','first','last','action','password','runtime-state'].forEach(name => {
        ids['iot-' + name] = {value: name === 'action' ? 'keep' : '', checked: false, disabled: false, textContent: '', type: 'password'};
    });
    if (runtime !== undefined) ids['iot-runtime'] = {textContent: runtime};
    ids['iot-label-WR_IOT_FORM_Message33'] = {textContent: 'RC checks driver'};
    ids['iot-label-WR_IOT_FORM_Message40'] = {textContent: '\x3c#WR_IOT_FORM_Message40#>'};
    ids.commit_btn = {};
    const calls = [], timers = [];
    const window = {confirm: () => true, document: {getElementById: id => ids[id]}, jQuery: {ajax: call => calls.push(call)},
        setTimeout: fn => timers.push(fn)};
    vm.runInNewContext(fs.readFileSync(__dirname + '/classic-config.js', 'utf8'), {window, Error, JSON, String});
    const p = {ids, calls, timers, window, id: name => ids['iot-' + name]};
    p.view = function (configured = true, enabled = false, fields = FIELDS, revision = 'b') {
        const token = calls.shift(); assert.strictEqual(token.url, '/wr_iot_token.cgi');
        token.success({token: 'a'.repeat(32)});
        const view = calls.shift(); assert.strictEqual(view.type, 'POST'); assert.strictEqual(view.url, '/wr_iot_view.cgi');
        assert.strictEqual(view.data.token, 'a'.repeat(32));
        const values = {};
        Object.keys(FIELDS).forEach(key => { values[key] = configured ? fields[key] : ''; });
        view.success(Object.assign({revision: revision.repeat(32), configured, enabled, key_present: configured}, values));
    };
    p.accept = function (url, id) {
        const write = calls.shift(); assert.strictEqual(write.url, url);
        write.sent = Object.assign({}, write.data);
        write.success({accepted: true, id: id.repeat(32)});
        return write;
    };
    p.result = function (id, state) {
        const poll = calls.shift(); assert.strictEqual(poll.url, '/wr_iot_result.cgi');
        assert.strictEqual(poll.data.id, id.repeat(32));
        poll.success({id: id.repeat(32), state});
    };
    // 2.4 GHz restart: token-only request, then radio state polls (null = error).
    p.restart = function (states) {
        const r = calls.shift(); assert.strictEqual(r.url, '/wr_iot_radio_restart.cgi');
        assert.deepStrictEqual(Object.keys(r.data), ['token']); r.success({accepted: true});
        states.forEach((s, i) => {
            if (i) { assert.strictEqual(timers.length, 1); timers.shift()(); }
            const c = calls.shift(); assert.strictEqual(c.url, '/wr_iot_radio_state.cgi');
            if (s === null) c.error(); else c.success(s);
        });
    };
    // The message the user sees: one line, never the same text twice.
    p.shown = function () {
        const top = ids['iot-message'].textContent, bottom = ids['iot-write-message'].textContent;
        assert(!(top && bottom), 'message shown twice: ' + top);
        return top || bottom;
    };
    p.window.wrIotConfig.init();
    return p;
}

// Runtime ON from httpd flags; automatic first read, no manual read button.
let p = page('1\n1\n1');
assert(p.id('ram').disabled);
assert(p.id('runtime-state').textContent.includes('працює'));
p.view(true, true);
assert(!p.id('ram').disabled && p.id('enabled').checked && p.id('ssid').value === '<IoT>');
assert(p.id('password').disabled && p.shown().includes('завантажено'));

// Nothing changed: no request.
p.id('ram').onclick();
assert.strictEqual(p.calls.length, 0); assert(p.shown().includes('Змін немає'));

// Password change while the network runs: RAM, then a 2.4 GHz restart. The
// driver opens ra2 only with the key loaded at radio start (#1694); RC turns
// the radio OFF and ON with the RAM profile, so the new key applies.
p.id('action').value = 'replace'; p.id('action').onchange();
p.id('password').value = 'new-password'; p.id('password').type = 'text';
p.id('ram').onclick();
assert.strictEqual(p.id('password').value, ''); assert.strictEqual(p.id('password').type, 'password');
assert(p.id('ram').disabled && p.shown().startsWith('1/2'));
p.view(true, true);
let write = p.accept('/wr_iot_edit_ram.cgi', '1');
assert.strictEqual(write.data.key_action, 'replace'); assert.strictEqual(write.sent.wr_iot_request_psk, 'new-password');
assert.strictEqual(write.data.wr_iot_request_psk, '');
assert.strictEqual(write.data.wr_iot_request_enable, '1'); assert.strictEqual(write.data.wr_iot_request_ssid, '<IoT>');
assert.strictEqual(write.data.wr_iot_request_start, '192.168.50.20'); assert.strictEqual(write.data.revision, 'b'.repeat(32));
p.result('1', 'queued'); assert.strictEqual(p.timers.length, 1); p.timers.shift()();
p.result('1', 'stored_in_ram');
p.view(true, true); assert(p.shown().startsWith('2/2') && p.shown().includes('2,4 ГГц'));
// Up before the restart, unreadable, down, Main back without IoT, then IoT.
p.restart([{main: true, iot: true}, null, {main: false, iot: false}, {main: true, iot: false}, {main: true, iot: true}]);
assert.strictEqual(p.timers.length, 0); p.view(true, true);
assert(p.shown().includes('з новими') && p.shown().includes('Записати'));
assert(p.id('runtime-state').textContent.includes('працює'));
assert(!p.id('ram').disabled && p.id('action').value === 'keep');
assert.strictEqual(p.calls.length, 0);

// Turning off: RAM with enable=0, then runtime OFF.
p.id('enabled').checked = false; p.id('enabled').onchange(); assert(!p.id('settings').hidden);
p.id('ram').onclick(); p.view(true, true);
write = p.accept('/wr_iot_edit_ram.cgi', '4'); assert.strictEqual(write.data.wr_iot_request_enable, '0');
assert.strictEqual(write.data.key_action, 'keep');
p.result('4', 'stored_in_ram'); p.view(true, false);
write = p.accept('/wr_iot_edit_runtime.cgi', '5'); assert.strictEqual(write.data.wr_iot_request_enable, '0');
p.result('5', 'applied'); p.view(true, false);
assert(p.shown().includes('вимкнена')); assert.strictEqual(p.calls.length, 0);

// New name while off and staying off: RAM, then the restart loads it; IoT
// is not expected to carry traffic.
p.id('ssid').value = 'Changed';
p.id('ram').onclick(); p.view(true, false);
write = p.accept('/wr_iot_edit_ram.cgi', '6'); assert.strictEqual(write.data.wr_iot_request_ssid, 'Changed');
p.result('6', 'stored_in_ram'); p.view(true, false, Object.assign({}, FIELDS, {ssid: 'Changed'}));
p.restart([{main: false, iot: false}, {main: true, iot: false}]);
p.view(true, false, Object.assign({}, FIELDS, {ssid: 'Changed'}));
assert(p.shown().includes('завантажено') && p.shown().includes('вимкнена'));
assert.strictEqual(p.calls.length, 0);

// Turning on: RAM with enable=1, then runtime ON.
p.id('enabled').checked = true; p.id('enabled').onchange(); assert(!p.id('settings').hidden);
p.id('ram').onclick(); p.view(true, false, Object.assign({}, FIELDS, {ssid: 'Changed'}));
write = p.accept('/wr_iot_edit_ram.cgi', '7'); assert.strictEqual(write.data.wr_iot_request_enable, '1');
p.result('7', 'stored_in_ram'); p.view(true, true, Object.assign({}, FIELDS, {ssid: 'Changed'}));
write = p.accept('/wr_iot_edit_runtime.cgi', '8'); assert.strictEqual(write.data.wr_iot_request_enable, '1');
p.result('8', 'applied'); p.view(true, true, Object.assign({}, FIELDS, {ssid: 'Changed'}));
assert(p.id('runtime-state').textContent.includes('працює'));

// Readback differs after the RAM write: stop before any radio action.
p = page('000'); p.view(true, false);
p.id('enabled').checked = true; p.id('ram').onclick(); p.view(true, false);
p.accept('/wr_iot_edit_ram.cgi', '9'); p.result('9', 'stored_in_ram');
p.view(true, false);
assert(p.shown().includes('інші налаштування')); assert.strictEqual(p.calls.length, 0);
assert(!p.id('ram').disabled);

// Profile changed elsewhere between load and Apply: no write.
p = page('000'); p.view(true, false);
p.id('ssid').value = 'Draft'; p.id('ram').onclick(); p.view(true, true);
assert(p.shown().includes('змінився')); assert.strictEqual(p.calls.length, 0);

// A busy service right after a request is read again, then the write continues.
p = page('000'); p.view(true, false);
p.id('enabled').checked = true; p.id('ram').onclick();
let token = p.calls.shift(); token.success({token: 'a'.repeat(32)});
p.calls.shift().success({error: 'unavailable_or_busy'});
assert.strictEqual(p.calls.length, 0); assert.strictEqual(p.timers.length, 1); p.timers.shift()();
p.view(true, false);
p.accept('/wr_iot_edit_ram.cgi', 'a'); p.result('a', 'rejected');
p.view(true, false);
assert(p.shown().includes('відхилено')); assert.strictEqual(p.calls.length, 0);

// Write refusals and an unconfirmed acceptance stop without retry.
for (const [reply, text] of [[{error: 'invalid_request'}, 'не прийняв'], [{error: 'unavailable_or_busy'}, 'зайнята або недоступна'], [{}, 'не підтверджено']]) {
    p = page('000'); p.view(true, false);
    p.id('enabled').checked = true; p.id('ram').onclick(); p.view(true, false);
    p.calls.shift().success(reply);
    assert(p.id('write-message').textContent.includes(text)); assert.strictEqual(p.calls.length, 0);
    assert(!p.id('ram').disabled);
}

// recovery_required is polled, never resubmitted; after the limit later reads name the request.
p = page('111'); p.view(true, true);
p.id('enabled').checked = false; p.id('ram').onclick(); p.view(true, true);
p.accept('/wr_iot_edit_ram.cgi', 'e'); p.result('e', 'stored_in_ram'); p.view(true, false);
p.accept('/wr_iot_edit_runtime.cgi', 'f'); p.result('f', 'recovery_required');
assert(p.shown().includes('RC checks driver'));
for (let i = 0; i < 120; i++) {
    assert.strictEqual(p.timers.length, 1); p.timers.shift()(); p.result('f', 'recovery_required');
}
assert(p.shown().includes('f'.repeat(32))); assert(!p.id('ram').disabled);
p.id('ram').onclick(); token = p.calls.shift(); token.success({token: 'a'.repeat(32)});
p.calls.shift().success({error: 'unavailable_or_busy'});
assert(p.shown().includes('f'.repeat(32))); assert.strictEqual(p.timers.length, 0);

// Unknown or unreadable status stops with the request id.
p = page('000'); p.view(true, false);
p.id('enabled').checked = true; p.id('ram').onclick(); p.view(true, false);
p.accept('/wr_iot_edit_ram.cgi', '0'); p.calls.shift().error();
assert(p.shown().includes('Не вдалося отримати статус') && p.shown().includes('0'.repeat(32)));

// Commit saves the current RAM profile to flash.
p = page('111'); p.view(true, true);
p.id('ssid').value = 'Unsaved draft';
p.ids.commit_btn.onclick(); p.view(true, true);
write = p.accept('/wr_iot_edit_save.cgi', 'b');
assert.strictEqual(write.data.wr_iot_request_ssid, '<IoT>'); assert.strictEqual(write.data.wr_iot_request_enable, '1');
assert.strictEqual(write.data.key_action, 'keep'); assert.strictEqual(write.data.wr_iot_request_psk, '');
p.ids.commit_btn.onclick(); assert.strictEqual(p.calls.length, 1);
p.result('b', 'saved_in_flash'); p.view(true, true);
assert(p.shown().includes('флеш'));

// Unknown runtime flags: the saved state decides the radio action.
p = page('1\n0\n1'); assert.strictEqual(p.id('runtime-state').textContent, '');
p.view(true, true); p.id('enabled').checked = false; p.id('ram').onclick(); p.view(true, true);
p.accept('/wr_iot_edit_ram.cgi', 'c'); p.result('c', 'stored_in_ram'); p.view(true, false);
assert.strictEqual(p.calls.shift().data.wr_iot_request_enable, '0');

// A failed first read leaves Apply as a read-only retry.
p = page(); p.calls.shift().success({token: 'bad'});
assert(!p.id('ram').disabled && p.shown().includes('повторити'));
p.id('ram').onclick(); p.view(false, false);
assert.strictEqual(p.calls.length, 0); assert.strictEqual(p.id('action').value, 'replace');
assert(!p.id('password').disabled && p.shown().includes('Перевірте'));
// Address change while the network runs: RAM, OFF, ON. Name and key are
// unchanged, so the loaded radio profile still matches.
p = page('111'); p.view(true, true);
const moved = Object.assign({}, FIELDS, {first: '192.168.50.30'});
p.id('first').value = '192.168.50.30'; p.id('ram').onclick();
assert(p.shown().startsWith('1/3'));
p.view(true, true);
write = p.accept('/wr_iot_edit_ram.cgi', '2'); assert.strictEqual(write.data.wr_iot_request_start, '192.168.50.30');
p.result('2', 'stored_in_ram'); assert(p.shown().startsWith('2/3'));
p.view(true, true, moved, 'c');
write = p.accept('/wr_iot_edit_runtime.cgi', '3');
assert.strictEqual(write.data.wr_iot_request_enable, '0'); assert.strictEqual(write.data.revision, 'c'.repeat(32));
p.result('3', 'applied'); assert(p.id('runtime-state').textContent.includes('вимкнена'));
p.view(true, true, moved, 'd');
write = p.accept('/wr_iot_edit_runtime.cgi', '4');
assert.strictEqual(write.data.wr_iot_request_enable, '1'); assert.strictEqual(write.data.wr_iot_request_start, '192.168.50.30');
p.result('4', 'applied'); p.view(true, true, moved);
assert(p.id('runtime-state').textContent.includes('працює'));
assert(p.shown().includes('увімкнена') && p.shown().includes('Записати'));
assert.strictEqual(p.calls.length, 0);

// A new name while off, then switching on in the same Apply: RAM, restart; IoT comes up.
p = page('000'); p.view(true, false);
const renamed = Object.assign({}, FIELDS, {ssid: 'IoT renamed'});
p.id('ssid').value = 'IoT renamed'; p.id('enabled').checked = true; p.id('ram').onclick();
assert(p.shown().startsWith('1/2'));
p.view(true, false); write = p.accept('/wr_iot_edit_ram.cgi', '5');
assert.strictEqual(write.data.wr_iot_request_enable, '1'); assert.strictEqual(write.data.wr_iot_request_ssid, 'IoT renamed');
p.result('5', 'stored_in_ram'); p.view(true, true, renamed);
p.restart([{main: false, iot: false}, {main: true, iot: true}]); p.view(true, true, renamed);
assert(p.shown().includes('з новими')); assert(p.id('runtime-state').textContent.includes('працює'));
assert.strictEqual(p.calls.length, 0);

// Radio switched off in Wireless settings: the restart is refused, nothing repeats.
p = page('111'); p.view(true, true);
p.id('ssid').value = 'IoT again'; p.id('ram').onclick(); p.view(true, true);
p.accept('/wr_iot_edit_ram.cgi', '6'); p.result('6', 'stored_in_ram');
p.view(true, true, Object.assign({}, FIELDS, {ssid: 'IoT again'}));
write = p.calls.shift(); assert.strictEqual(write.url, '/wr_iot_radio_restart.cgi'); write.success({error: 'radio_off'});
assert(p.shown().includes('вимкнене')); assert(!p.id('ram').disabled);
assert.strictEqual(p.calls.length, 0); assert.strictEqual(p.timers.length, 0);

// No Main DOWN seen within 30 s: the restart is reported unconfirmed, never resent.
p = page('111'); p.view(true, true);
p.id('ssid').value = 'IoT once'; p.id('ram').onclick(); p.view(true, true);
p.accept('/wr_iot_edit_ram.cgi', '7'); p.result('7', 'stored_in_ram');
p.view(true, true, Object.assign({}, FIELDS, {ssid: 'IoT once'}));
p.restart(Array(31).fill({main: true, iot: true}));
assert(p.shown().includes('не підтверджено')); assert(!p.id('ram').disabled);
assert.strictEqual(p.calls.length, 0); assert.strictEqual(p.timers.length, 0);

// Field checks before any request: the router counts bytes, not letters.
p = page('111'); p.view(true, true);
assert.strictEqual(p.id('write-message').textContent, p.shown()); assert.strictEqual(p.id('message').textContent, '');
p.id('ssid').value = 'Ж'.repeat(17);
p.id('ram').onclick(); assert.strictEqual(p.calls.length, 0); assert(p.shown().includes('32 байтів'));
p.id('ssid').value = 'Ж'.repeat(16); p.id('action').value = 'replace'; p.id('action').onchange();
p.id('password').value = 'short12';
p.id('ram').onclick(); assert.strictEqual(p.calls.length, 0); assert(p.shown().includes('від 8 до 63'));
assert.strictEqual(p.id('password').value, 'short12');
p.id('password').value = 'Ж'.repeat(32);
p.id('ram').onclick(); assert.strictEqual(p.calls.length, 0); assert(p.shown().includes('від 8 до 63'));
p.id('password').value = 'Ж'.repeat(31);
p.id('ram').onclick(); assert.strictEqual(p.calls.length, 1); assert.strictEqual(p.id('password').value, '');
p.view(true, true); write = p.accept('/wr_iot_edit_ram.cgi', 'd');
assert.strictEqual(write.sent.wr_iot_request_ssid, 'Ж'.repeat(16)); assert.strictEqual(write.sent.wr_iot_request_psk, 'Ж'.repeat(31));

console.log('PASS Classic IoT page: Apply = RAM write plus radio switch (OFF then ON for new addresses; new name or key: RAM then 2.4 GHz restart confirmed by Main down/up and IoT traffic, radio-off refusal and unconfirmed restart reported once), Commit = flash, automatic reads with busy retry, readback and drift checks, no write retry, secret clearing; simulated network only');
