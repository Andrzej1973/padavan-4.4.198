(function (root) {
    'use strict';
    // Apply works like the Guest Wi-Fi page: it stores the settings in RAM and
    // switches the network now (OFF, ON, or OFF then ON for new settings).
    // The change lasts until reboot; the top "Commit" button saves to flash.
    var FIELDS = ['ssid', 'gateway', 'mask', 'first', 'last'];
    var READ_RETRIES = 10, POLL_LIMIT = 120;
    var token = '', revision = '', busy = false, generation = 0, loaded = false;
    var profile = null, baseline = '', runtimeOn = null, recoveryId = '';
    function element(id) { return root.document.getElementById(id); }
    function label(key, fallback) {
        var node = element('iot-label-' + key);
        var value = node && node.textContent;
        // Avoid emitting a translation opener in the served JavaScript.
        return value && value.indexOf('\x3c#') !== 0 ? value : fallback;
    }
    // One place for a message: the top line until the profile has loaded,
    // then the line next to Apply. The top line is cleared, not duplicated.
    function message(text) {
        var top = element('iot-message'), bottom = element('iot-write-message');
        if (loaded && bottom) {
            bottom.textContent = text;
            if (top) top.textContent = '';
        } else {
            if (top) top.textContent = text;
            if (bottom) bottom.textContent = '';
        }
    }
    // The router counts bytes: a Cyrillic letter takes two.
    function utf8Length(text) {
        try { return unescape(encodeURIComponent(text)).length; } catch (error) { return -1; }
    }
    function fieldProblem() {
        var ssid = utf8Length(element('iot-ssid').value), psk, length;
        if (ssid < 1 || ssid > 32) {
            return label('WR_IOT_FORM_Message45', 'Назва мережі має бути від 1 до 32 байтів. Кирилична літера займає 2 байти.');
        }
        if (element('iot-action').value === 'keep') { return ''; }
        psk = element('iot-password').value; length = utf8Length(psk);
        if (/^[0-9A-Fa-f]{64}$/.test(psk) || (length >= 8 && length <= 63)) { return ''; }
        return label('WR_IOT_FORM_Message46', 'Пароль має бути від 8 до 63 байтів (кирилична літера займає 2 байти) або 64 шістнадцяткові символи.');
    }
    function lock(value) {
        busy = value;
        element('iot-ram').disabled = value;
        var remove = element('iot-delete');
        if (remove) remove.disabled = value || !profile;
    }
    function request(url, data, done) {
        root.jQuery.ajax({url: url, type: 'POST', data: data, dataType: 'json', timeout: 4000,
            contentType: 'application/x-www-form-urlencoded',
            success: function (reply) { done(null, reply); },
            error: function () { done(new Error('request_failed')); }});
    }
    // Runtime flags rendered by httpd: all three 1 = on, all three 0 = off.
    function readRuntime() {
        var node = element('iot-runtime');
        var value = node ? String(node.textContent).replace(/\s/g, '') : '';
        runtimeOn = value === '111' ? true : value === '000' ? false : null;
        showRuntime();
    }
    function showRuntime() {
        var node = element('iot-runtime-state');
        if (!node) { return; }
        node.textContent = runtimeOn === true ? label('WR_IOT_FORM_Message42', 'Мережа IoT зараз працює.') :
            runtimeOn === false ? label('WR_IOT_FORM_Message43', 'Мережа IoT зараз вимкнена.') : '';
    }
    function snapshot(view) {
        return JSON.stringify([view.configured, view.enabled, view.key_present,
            view.ssid, view.gateway, view.mask, view.first, view.last]);
    }
    function valid(view) {
        return view && /^[0-9a-f]{32}$/.test(view.revision) &&
            typeof view.configured === 'boolean' && typeof view.enabled === 'boolean' &&
            typeof view.key_present === 'boolean' && view.configured === view.key_present &&
            !FIELDS.some(function (key) {
                return typeof view[key] !== 'string' || view[key].length > (key === 'ssid' ? 32 : 15);
            }) && (view.configured || (!view.enabled && FIELDS.every(function (key) { return view[key] === ''; })));
    }
    // Fresh token and revision before every write. A busy service is retried
    // briefly: it is the normal state right after a previous request ends.
    function read(done, attempt) {
        var serial = generation;
        attempt = attempt || 0;
        revision = '';
        root.jQuery.ajax({url: '/wr_iot_token.cgi', dataType: 'json', cache: false, timeout: 4000,
            success: function (reply) {
                if (serial !== generation) { return; }
                if (!reply || !/^[0-9a-f]{32}$/.test(reply.token)) {
                    done(label('WR_IOT_FORM_Message02', 'Не вдалося отримати дозвіл на читання IoT.')); return;
                }
                token = reply.token;
                request('/wr_iot_view.cgi', {token: token}, function (error, view) {
                    if (serial !== generation) { return; }
                    if (error) { done(label('WR_IOT_FORM_Message03', 'Не вдалося отримати відповідь на запит читання IoT.')); return; }
                    if (view && view.error === 'invalid_request') {
                        done(label('WR_IOT_FORM_Message04', 'Сервер відхилив запит читання IoT.')); return;
                    }
                    if (view && view.error === 'unavailable_or_busy') {
                        if (recoveryId) {
                            done(label('WR_IOT_FORM_Message19', 'Потрібне відновлення IoT. Застосування заблоковане.') +
                                label('WR_IOT_FORM_Message24', '. ID запиту:') + ' ' + recoveryId);
                            return;
                        }
                        if (attempt < READ_RETRIES) {
                            root.setTimeout(function () { if (serial === generation) { read(done, attempt + 1); } }, 1000);
                            return;
                        }
                        done(label('WR_IOT_FORM_Message05', 'Служба налаштувань IoT зайнята або недоступна.')); return;
                    }
                    if (!valid(view)) { done(label('WR_IOT_FORM_Message06', 'Сервер повернув некоректні дані IoT.')); return; }
                    recoveryId = '';
                    revision = view.revision;
                    profile = view.configured ? {enabled: view.enabled} : null;
                    if (profile) { FIELDS.forEach(function (key) { profile[key] = view[key]; }); }
                    done(null, view);
                });
            }, error: function () {
                if (serial === generation) { done(label('WR_IOT_FORM_Message12', 'Не вдалося отримати відповідь на запит дозволу IoT.')); }
            }});
    }
    function render(view) {
        baseline = snapshot(view);
        element('iot-enabled').checked = view.enabled;
        FIELDS.forEach(function (key) { element('iot-' + key).value = view[key]; });
        element('iot-action').value = view.key_present ? 'keep' : 'replace';
        clearPassword();
        updateKey(); updateVisibility();
        loaded = true;
    }
    function clearPassword() {
        element('iot-password').value = ''; element('iot-password').type = 'password';
    }
    function fail(reason) {
        lock(false);
        message(reason + ' ' + label('WR_IOT_FORM_Message34', 'Натисніть «Застосувати», щоб повторити.'));
    }
    function load(text) {
        lock(true); message(label('WR_IOT_FORM_Message01', 'Читання налаштувань…'));
        read(function (reason, view) {
            if (reason) { loaded = false; fail(reason); return; }
            render(view); lock(false); message(text);
        });
    }
    function updateVisibility() {
        // Settings stay visible when the network is off: a new name or key is
        // prepared while off, committed, and used after the reboot.
        var enabled = element('iot-enabled').checked;
        element('iot-settings').hidden = false;
        if (!enabled) { element('iot-password').type = 'password'; }
    }
    function updateKey() {
        var keep = element('iot-action').value === 'keep';
        element('iot-password').disabled = keep;
        if (keep) { clearPassword(); }
    }
    function captureDraft() {
        var draft = {enabled: element('iot-enabled').checked, action: element('iot-action').value,
            password: element('iot-action').value === 'keep' ? '' : element('iot-password').value};
        FIELDS.forEach(function (key) { draft[key] = element('iot-' + key).value; });
        clearPassword();
        return draft;
    }
    // The driver opens ra2 only with the name and key it loaded at 2.4 GHz
    // start (#1694). New ones are stored in RAM, then the 2.4 GHz radio
    // restarts; RC turns it OFF and ON with the RAM profile, so IoT comes up
    // with them (or stays off with them loaded). Other changes switch now.
    function plan(draft) {
        var steps = [];
        var credentials = !profile || draft.action !== 'keep' || draft.ssid !== profile.ssid;
        var network = !!profile && FIELDS.some(function (key) { return key !== 'ssid' && draft[key] !== profile[key]; });
        var on = runtimeOn === null ? !!(profile && profile.enabled) : runtimeOn;
        if (credentials || network || draft.enabled !== profile.enabled) { steps.push({kind: 'ram'}); }
        if (credentials) { steps.push({kind: 'restart', enabled: draft.enabled ? 1 : 0}); return steps; }
        if (on && (!draft.enabled || network)) { steps.push({kind: 'runtime', enabled: 0}); }
        if (draft.enabled && (!on || network)) { steps.push({kind: 'runtime', enabled: 1}); }
        return steps;
    }
    function stepText(job) {
        var step = job.steps[job.index], prefix = (job.index + 1) + '/' + job.steps.length + ': ';
        if (step.kind === 'ram') { return prefix + label('WR_IOT_FORM_Message37', 'Збереження налаштувань у RAM…'); }
        if (step.kind === 'delete') { return prefix + label('WR_IOT_FORM_Message27', 'Передавання запиту…'); }
        if (step.kind === 'save') { return prefix + label('WR_IOT_FORM_Message27', 'Передавання запиту…'); }
        if (step.kind === 'restart') { return prefix + label('WR_IOT_FORM_Message47', 'Перезапуск радіо 2,4 ГГц, щоб нові назва чи пароль IoT почали діяти. Основна й гостьова мережі 2,4 ГГц зникнуть приблизно на хвилину…'); }
        return prefix + (step.enabled ? label('WR_IOT_FORM_Message39', 'Увімкнення мережі IoT…') :
            label('WR_IOT_FORM_Message38', 'Вимкнення мережі IoT…'));
    }
    function payload(step, view, draft) {
        var source = step.kind === 'ram' ? draft : view;
        if (step.kind === 'restart') { return {token: token}; }
        var data = {token: token, revision: revision, key_action: 'keep', wr_iot_request_psk: '',
            wr_iot_request_enable: '0'};
        FIELDS.forEach(function (key) {
            data['wr_iot_request_' + (key === 'first' ? 'start' : key === 'last' ? 'end' : key)] = source[key];
        });
        if (step.kind === 'ram') {
            data.key_action = draft.action; data.wr_iot_request_psk = draft.password;
            data.wr_iot_request_enable = draft.enabled ? '1' : '0';
        } else if (step.kind === 'runtime') {
            data.wr_iot_request_enable = String(step.enabled);
        } else if (step.kind === 'save') {
            data.wr_iot_request_enable = view.enabled ? '1' : '0';
        } else if (step.kind === 'delete') {
            data.key_action = 'delete';
            ['ssid', 'gateway', 'mask', 'start', 'end'].forEach(function (key) { data['wr_iot_request_' + key] = ''; });
        }
        return data;
    }
    var PATHS = {ram: '/wr_iot_edit_ram.cgi', runtime: '/wr_iot_edit_runtime.cgi',
        save: '/wr_iot_edit_save.cgi', delete: '/wr_iot_edit_ram.cgi', restart: '/wr_iot_radio_restart.cgi'};
    var RESTART_DOWN_LIMIT = 30, RESTART_LIMIT = 150;
    var DONE = {ram: 'stored_in_ram', runtime: 'applied', save: 'saved_in_flash', delete: 'stored_in_ram'};
    function run(job) {
        var step = job.steps[job.index];
        generation++;
        lock(true); message(stepText(job));
        read(function (reason, view) {
            if (reason) { job.draft.password = ''; fail(reason); return; }
            if (job.expected && snapshot(view) !== job.expected) {
                job.draft.password = ''; render(view); lock(false);
                message(label('WR_IOT_FORM_Message10', 'Служба підтвердила запис, але повторне читання повернуло інші налаштування.'));
                return;
            }
            if (job.index === 0 && snapshot(view) !== job.baseline) {
                job.draft.password = '';
                render(view); lock(false);
                message(label('WR_IOT_FORM_Message07', 'Профіль IoT змінився. Перевірте актуальні налаштування перед записом.'));
                return;
            }
            if ((step.kind === 'runtime' || step.kind === 'save') && !view.configured) {
                job.draft.password = ''; render(view); lock(false);
                message(label('WR_IOT_FORM_Message08', 'Спочатку збережіть профіль IoT.')); return;
            }
            var data = payload(step, view, job.draft), serial = ++generation;
            if (step.kind === 'ram') { job.draft.password = ''; }
            request(PATHS[step.kind], data, function (error, reply) {
                data.wr_iot_request_psk = '';
                if (serial !== generation) { return; }
                if (step.kind === 'restart') {
                    if (!error && reply && reply.accepted === true) { watch(job, serial, 0, false); return; }
                    lock(false);
                    message(!error && reply && reply.error === 'radio_off' ?
                        label('WR_IOT_FORM_Message51', 'Радіо 2,4 ГГц вимкнене в налаштуваннях бездротової мережі. Нові назва чи пароль IoT почнуть діяти, коли радіо ввімкнеться.') :
                        label('WR_IOT_FORM_Message50', 'Збережено в RAM, але перезапуск 2,4 ГГц не підтверджено. Перевірте сторінку бездротової мережі 2,4 ГГц; нові назва чи пароль почнуть діяти після «Записати» і перезавантаження.'));
                    return;
                }
                if (!error && reply && (reply.error === 'invalid_request' || reply.error === 'unavailable_or_busy')) {
                    lock(false);
                    message(reply.error === 'invalid_request' ?
                        label('WR_IOT_FORM_Message28', 'Роутер не прийняв введені дані. Перевірте назву мережі, пароль і адреси.') :
                        label('WR_IOT_FORM_Message29', 'Служба запису IoT зайнята або недоступна. Запис не підтверджено.'));
                    return;
                }
                if (error || !reply || reply.accepted !== true || !/^[0-9a-f]{32}$/.test(reply.id)) {
                    lock(false); message(label('WR_IOT_FORM_Message30', 'Прийняття запиту не підтверджено. Автоматичного повтору немає.')); return;
                }
                message(stepText(job) + ' ' + label('WR_IOT_FORM_Message31', 'Запит у черзі. Очікування результату…'));
                poll(job, reply.id, serial, 0);
            });
        });
    }
    function poll(job, id, serial, attempts) {
        var step = job.steps[job.index];
        root.jQuery.ajax({url: '/wr_iot_result.cgi', data: {id: id}, dataType: 'json', cache: false, timeout: 4000,
            success: function (reply) {
                if (serial !== generation) { return; }
                if (!reply || reply.id !== id) { uncertain(label('WR_IOT_FORM_Message14', 'Відповідь статусу не збігається із запитом'), id); return; }
                if (reply.state === DONE[step.kind]) {
                    if (step.kind === 'runtime') { runtimeOn = step.enabled === 1; showRuntime(); }
                    // The next read must return exactly what was stored.
                    if (step.kind === 'ram') {
                        job.expected = JSON.stringify([true, job.draft.enabled, true].concat(
                            FIELDS.map(function (key) { return job.draft[key]; })));
                    } else if (step.kind === 'delete') {
                        job.expected = JSON.stringify([false, false, false, '', '', '', '', '']);
                    }
                    job.index++;
                    if (job.index < job.steps.length) { run(job); return; }
                    finish(job);
                } else if (reply.state === 'rejected') {
                    load(label('WR_IOT_FORM_Message18', 'Запит відхилено. Сторінка перечитала актуальні налаштування — перевірте їх і застосуйте ще раз.'));
                } else if (reply.state === 'queued' || reply.state === 'running' ||
                    reply.state === 'recovery_required' || reply.state === 'recovery') {
                    if (attempts < POLL_LIMIT) {
                        if (reply.state === 'recovery_required' || reply.state === 'recovery') {
                            message(label('WR_IOT_FORM_Message33',
                                'Очікуємо підтвердження поточного запиту від RC. Запит не буде надіслано повторно.'));
                        }
                        root.setTimeout(function () { poll(job, id, serial, attempts + 1); }, 500);
                    } else if (reply.state === 'recovery_required' || reply.state === 'recovery') {
                        revision = '';
                        recoveryId = id;
                        uncertain(label('WR_IOT_FORM_Message19', 'RC повідомила recovery_required; потрібне відновлення'), id);
                    } else {
                        uncertain(label('WR_IOT_FORM_Message21', 'Час очікування статусу вичерпано'), id);
                    }
                } else if (reply.state === 'unknown') {
                    uncertain(label('WR_IOT_FORM_Message20', 'Status CGI повернув невідомий статус'), id);
                } else {
                    uncertain(label('WR_IOT_FORM_Message22', 'Status CGI повернув неочікуваний стан'), id);
                }
            }, error: function () { uncertain(label('WR_IOT_FORM_Message23', 'Не вдалося отримати статус запиту'), id); }});
        function uncertain(reason, requestId) {
            if (serial !== generation) { return; }
            lock(false); message(reason + label('WR_IOT_FORM_Message24', '. ID запиту:') + ' ' + requestId + label('WR_IOT_FORM_Message25', '. Запит не повторюється автоматично.'));
        }
    }
    // The restart is confirmed by the 2.4 GHz Main going down and coming back
    // (and IoT carrying traffic when it should be on); the page never repeats it.
    function watch(job, serial, ticks, down) {
        var step = job.steps[job.index];
        function next(state) {
            if (serial !== generation) { return; }
            if (!down && state && state.main === false) { down = true; }
            if (down && state && state.main === true && (!step.enabled || state.iot === true)) {
                runtimeOn = step.enabled === 1; showRuntime();
                job.index++; finish(job); return;
            }
            if ((!down && ticks >= RESTART_DOWN_LIMIT) || ticks >= RESTART_LIMIT) {
                lock(false);
                message(label('WR_IOT_FORM_Message50', 'Збережено в RAM, але перезапуск 2,4 ГГц не підтверджено. Перевірте сторінку бездротової мережі 2,4 ГГц; нові назва чи пароль почнуть діяти після «Записати» і перезавантаження.'));
                return;
            }
            root.setTimeout(function () { watch(job, serial, ticks + 1, down); }, 1000);
        }
        root.jQuery.ajax({url: '/wr_iot_radio_state.cgi', dataType: 'json', cache: false, timeout: 3000,
            success: function (reply) { next(reply); }, error: function () { next(null); }});
    }
    function finish(job) {
        var kind = job.steps[job.steps.length - 1].kind;
        var last = job.steps[job.steps.length - 1];
        var text = kind === 'restart' ? (last.enabled ?
                label('WR_IOT_FORM_Message48', 'Застосовано. Радіо 2,4 ГГц перезапущено, мережа IoT працює з новими назвою чи паролем. Щоб зберегти після перезавантаження, натисніть «Записати».') :
                label('WR_IOT_FORM_Message49', 'Застосовано. Нові назву чи пароль IoT завантажено, мережа IoT вимкнена. Щоб зберегти після перезавантаження, натисніть «Записати».')) :
            kind === 'ram' ? label('WR_IOT_FORM_Message09', 'Збережено в RAM і підтверджено повторним читанням.') :
            kind === 'save' ? label('WR_IOT_FORM_Message16', 'Профіль IoT записано у флеш. Він діятиме після перезавантаження.') :
            kind === 'delete' ? label('WR_IOT_FORM_Deleted', 'Профіль IoT видалено з RAM. Після перезавантаження старий профіль може повернутися. Введіть нові налаштування.') :
            runtimeOn === true ? label('WR_IOT_FORM_Message40', 'Застосовано. Мережа IoT увімкнена. Щоб зберегти її після перезавантаження, натисніть «Записати».') :
            runtimeOn === false ? label('WR_IOT_FORM_Message41', 'Застосовано. Мережа IoT вимкнена. Щоб зберегти це після перезавантаження, натисніть «Записати».') :
            label('WR_IOT_FORM_Message09', 'Збережено в RAM і підтверджено повторним читанням.');
        lock(true); message(label('WR_IOT_FORM_Message01', 'Читання налаштувань…'));
        read(function (reason, view) {
            if (reason) { loaded = false; fail(reason); return; }
            render(view); lock(false);
            message(job.expected && snapshot(view) !== job.expected ?
                label('WR_IOT_FORM_Message10', 'Служба підтвердила запис, але повторне читання повернуло інші налаштування.') : text);
        });
    }
    function start(steps, draft) {
        run({steps: steps, draft: draft, index: 0, baseline: baseline});
    }
    function apply() {
        if (busy) { return; }
        if (!loaded) { load(label('WR_IOT_FORM_Message35', 'Налаштування завантажено. Перевірте їх і натисніть «Застосувати».')); return; }
        // Checked before the password field is cleared, so it can be corrected.
        var problem = fieldProblem();
        if (problem) { message(problem); return; }
        var draft = captureDraft(), steps = plan(draft);
        if (!steps.length) { message(label('WR_IOT_FORM_Message36', 'Змін немає.')); return; }
        start(steps, draft);
    }
    root.wrIotConfig = {init: function () {
        element('iot-action').onchange = updateKey;
        element('iot-enabled').onchange = updateVisibility;
        element('iot-ram').onclick = apply;
        var remove = element('iot-delete');
        if (remove) remove.onclick = function () {
            if (busy || !loaded || !profile) { return; }
            if (runtimeOn === true) { message(label('WR_IOT_FORM_Message44', 'Спочатку вимкніть мережу IoT.')); return; }
            if (root.confirm(label('WR_IOT_FORM_DeleteConfirm', 'Видалити збережений профіль IoT? Спочатку вимкніть мережу.'))) {
                start([{kind: 'delete'}], {password: ''});
            }
        };
        var commit = element('commit_btn');
        if (commit) {
            commit.disabled = false;
            commit.onclick = function () {
                if (busy || !loaded) { return; }
                if (!profile) { message(label('WR_IOT_FORM_Message08', 'Спочатку збережіть профіль IoT.')); return; }
                if (root.confirm(label('WR_IOT_FORM_Message32', 'Записати профіль IoT у флеш-пам’ять?'))) {
                    start([{kind: 'save'}], {password: ''});
                }
            };
        }
        readRuntime();
        updateKey(); updateVisibility();
        load(label('WR_IOT_FORM_Message11', 'Налаштування завантажено.'));
    }};
}(window));
