(function (root) {
    'use strict';
    var token = '', revision = '', busy = false, generation = 0;
    var runtimeProfile = null, baseline = '', recoveryId = '';
    function element(id) { return root.document.getElementById(id); }
    function label(key, fallback) {
        var node = element('iot-label-' + key);
        var value = node && node.textContent;
        // Avoid emitting a translation opener in the served JavaScript.
        return value && value.indexOf('\x3c#') !== 0 ? value : fallback;
    }
    function message(text) {
        element('iot-message').textContent = text;
        element('iot-write-message').textContent = text;
    }
    function lock(value) {
        busy = value;
        ['iot-refresh', 'iot-ram'].forEach(function (id) {
            element(id).disabled = value || (id !== 'iot-refresh' && !revision);
        });
        var remove = element('iot-delete');
        if (remove) remove.disabled = value || !revision || !runtimeProfile;
    }
    function request(url, data, done) {
        root.jQuery.ajax({url: url, type: 'POST', data: data, dataType: 'json', timeout: 4000,
            contentType: 'application/x-www-form-urlencoded',
            success: function (reply) { done(null, reply); },
            error: function () { done(new Error('request_failed')); }});
    }
    function refresh(forFlash, resumeSave, expected, resumeRuntime, resumeDelete, storeAfterRuntime) {
        if (busy) { return; }
        revision = ''; runtimeProfile = null; lock(true); message(label('WR_IOT_FORM_Message01', 'Читання налаштувань…'));
        root.jQuery.ajax({url: '/wr_iot_token.cgi', dataType: 'json', cache: false, timeout: 4000,
            success: function (reply) {
                if (!reply || !/^[0-9a-f]{32}$/.test(reply.token)) {
                    finish(label('WR_IOT_FORM_Message02', 'Не вдалося отримати дозвіл на читання IoT.')); return;
                }
                token = reply.token;
                request('/wr_iot_view.cgi', {token: token}, function (error, view) {
                    if (error) { finish(label('WR_IOT_FORM_Message03', 'Не вдалося отримати відповідь на запит читання IoT.')); return; }
                    if (view && view.error === 'invalid_request') {
                        finish(label('WR_IOT_FORM_Message04', 'Сервер відхилив запит читання IoT.')); return;
                    }
                    if (view && view.error === 'unavailable_or_busy') {
                        if (recoveryId) {
                            finish(label('WR_IOT_FORM_Message19', 'Потрібне відновлення IoT. Застосування заблоковане.') +
                                label('WR_IOT_FORM_Message24', '. ID запиту:') + ' ' + recoveryId);
                            return;
                        }
                        finish(label('WR_IOT_FORM_Message05', 'Служба налаштувань IoT зайнята або недоступна.')); return;
                    }
                    if (!view || !/^[0-9a-f]{32}$/.test(view.revision) ||
                        typeof view.configured !== 'boolean' || typeof view.enabled !== 'boolean' ||
                        typeof view.key_present !== 'boolean' || view.configured !== view.key_present ||
                        ['ssid', 'gateway', 'mask', 'first', 'last'].some(function (key) {
                            return typeof view[key] !== 'string' || view[key].length > (key === 'ssid' ? 32 : 15);
                        }) || (!view.configured && (view.enabled || ['ssid', 'gateway', 'mask', 'first', 'last'].some(function (key) { return view[key] !== ''; })))) {
                        finish(label('WR_IOT_FORM_Message06', 'Сервер повернув некоректні дані IoT.')); return;
                    }
                    var current = JSON.stringify([view.configured, view.enabled, view.key_present,
                        view.ssid, view.gateway, view.mask, view.first, view.last]);
                    if ((resumeSave || resumeDelete || resumeRuntime !== undefined) && current !== baseline) {
                        finish(label('WR_IOT_FORM_Message07', 'Профіль IoT змінився. Перевірте актуальні налаштування перед записом.'));
                        return;
                    }
                    baseline = current;
                    recoveryId = '';
                    revision = view.revision;
                    if (view.configured) {
                        runtimeProfile = {enabled: view.enabled};
                        ['ssid','gateway','mask','first','last'].forEach(function (key) { runtimeProfile[key] = view[key]; });
                    }
                    if (resumeDelete) {
                        lock(false);
                        submit('delete', undefined, true);
                        return;
                    }
                    if (resumeSave) {
                        lock(false);
                        submit('ram', resumeSave.enabled, true);
                        return;
                    }
                    if (resumeRuntime !== undefined) {
                        lock(false);
                        submit(storeAfterRuntime ? 'toggle' : 'runtime', resumeRuntime, true);
                        return;
                    }
                    if (forFlash) {
                        lock(false);
                        if (!runtimeProfile) {
                            message(label('WR_IOT_FORM_Message08', 'Спочатку збережіть профіль IoT.'));
                            return;
                        }
                        submit('save', runtimeProfile.enabled ? 1 : 0, true);
                        return;
                    }
                    element('iot-enabled').checked = view.enabled;
                    ['ssid', 'gateway', 'mask', 'first', 'last'].forEach(function (key) { element('iot-' + key).value = view[key]; });
                    element('iot-action').value = view.key_present ? 'keep' : 'replace';
                    element('iot-password').value = ''; element('iot-password').type = 'password';
                    updateKey(); updateVisibility(); lock(false);
                    message(expected ?
                        (current === expected ?
                            (view.configured ? label('WR_IOT_FORM_Message09', 'Збережено в RAM і підтверджено повторним читанням.') :
                                label('WR_IOT_FORM_Deleted', 'Профіль IoT видалено з RAM. Після перезавантаження старий профіль може повернутися. Введіть нові налаштування.')) :
                            label('WR_IOT_FORM_Message10', 'Служба підтвердила запис, але повторне читання повернуло інші налаштування.')) :
                        label('WR_IOT_FORM_Message11', 'Налаштування завантажено.'));
                });
            }, error: function () { finish(label('WR_IOT_FORM_Message12', 'Не вдалося отримати відповідь на запит дозволу IoT.')); }});
        function finish(reason) { lock(false); message(reason + ' ' + label('WR_IOT_FORM_Message13', 'Повторіть читання.')); }
    }
    function updateVisibility() {
        var enabled = element('iot-enabled').checked;
        element('iot-settings').hidden = !enabled;
        if (!enabled) { element('iot-password').type = 'password'; }
    }
    function updateKey() {
        var keep = element('iot-action').value === 'keep';
        element('iot-password').disabled = keep;
        if (keep) { element('iot-password').value = ''; element('iot-password').type = 'password'; }
    }
    function poll(id, serial, attempts, mode, expected) {
        root.jQuery.ajax({url: '/wr_iot_result.cgi', data: {id: id}, dataType: 'json', cache: false, timeout: 4000,
            success: function (reply) {
                if (serial !== generation) { return; }
                if (!reply || reply.id !== id) { uncertain(label('WR_IOT_FORM_Message14', 'Відповідь статусу не збігається із запитом'), id); return; }
                if (((mode === 'runtime' || mode === 'toggle') && reply.state === 'applied') ||
                    ((mode === 'ram' || mode === 'delete') && reply.state === 'stored_in_ram') ||
                    (mode === 'save' && reply.state === 'saved_in_flash') || reply.state === 'rejected') {
                    lock(false);
                    if (mode === 'toggle' && reply.state === 'applied') {
                        refresh(false, {enabled: expected});
                        return;
                    }
                    if ((mode === 'ram' || mode === 'delete') && reply.state === 'stored_in_ram') {
                        refresh(false, false, expected);
                        return;
                    }
                    message(reply.state === 'applied' ? label('WR_IOT_FORM_Message15', 'Запит перемикання виконано.') : reply.state === 'saved_in_flash' ? label('WR_IOT_FORM_Message16', 'Збережено у flash. Мережу не активовано цією дією.') :
                        reply.state === 'stored_in_ram' ? label('WR_IOT_FORM_Message17', 'Збережено в RAM. Після перезавантаження ці зміни можуть зникнути.') :
                        label('WR_IOT_FORM_Message18', 'Запит відхилено. Прочитайте актуальні налаштування.'));
                } else if (reply.state === 'queued' || reply.state === 'running' ||
                    reply.state === 'recovery_required' || reply.state === 'recovery') {
                    if (attempts < 120) {
                        if (reply.state === 'recovery_required' || reply.state === 'recovery') {
                            message(label('WR_IOT_FORM_Message33',
                                'RC ще перевіряє початковий стан драйвера. Очікую результат цього запиту; його не буде надіслано повторно.'));
                        }
                        root.setTimeout(function () { poll(id, serial, attempts + 1, mode, expected); }, 500);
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
    function submit(mode, enabled, fresh) {
        if (busy || !revision) { return; }
        if (!fresh) {
            if (mode === 'ram') { refresh(false, {}); }
            if (mode === 'runtime' || mode === 'toggle') { refresh(false, false, null, enabled, false, mode === 'toggle'); }
            return;
        }
        var paths = {delete: '/wr_iot_edit_ram.cgi', ram: '/wr_iot_edit_ram.cgi', save: '/wr_iot_edit_save.cgi', runtime: '/wr_iot_edit_runtime.cgi', toggle: '/wr_iot_edit_runtime.cgi'};
        if (!paths[mode]) { return; }
        if ((mode === 'runtime' || mode === 'toggle' || mode === 'save' ||
            (mode === 'ram' && enabled !== undefined)) && (!runtimeProfile || (enabled !== 0 && enabled !== 1))) { return; }
        var data = {token: token, revision: revision, key_action: element('iot-action').value,
            wr_iot_request_enable: element('iot-enabled').checked ? '1' : '0',
            wr_iot_request_ssid: element('iot-ssid').value,
            wr_iot_request_psk: element('iot-action').value === 'keep' ? '' : element('iot-password').value,
            wr_iot_request_gateway: element('iot-gateway').value, wr_iot_request_mask: element('iot-mask').value,
            wr_iot_request_start: element('iot-first').value, wr_iot_request_end: element('iot-last').value};
        if (mode === 'runtime' || mode === 'toggle' || mode === 'save' ||
            (mode === 'ram' && enabled !== undefined)) {
            data.key_action = 'keep'; data.wr_iot_request_psk = ''; data.wr_iot_request_enable = String(enabled);
            data.wr_iot_request_ssid = runtimeProfile.ssid; data.wr_iot_request_gateway = runtimeProfile.gateway;
            data.wr_iot_request_mask = runtimeProfile.mask; data.wr_iot_request_start = runtimeProfile.first;
            data.wr_iot_request_end = runtimeProfile.last;
        }
        if (mode === 'delete') {
            data.key_action = 'delete'; data.wr_iot_request_enable = '0';
            ['ssid','psk','gateway','mask','start','end'].forEach(function (key) {
                data['wr_iot_request_' + key] = '';
            });
        }
        var expected = mode === 'toggle' ? enabled : mode === 'delete' ? JSON.stringify([false, false, false, '', '', '', '', '']) : mode === 'ram' ? JSON.stringify([true, data.wr_iot_request_enable === '1', true,
            data.wr_iot_request_ssid, data.wr_iot_request_gateway, data.wr_iot_request_mask,
            data.wr_iot_request_start, data.wr_iot_request_end]) : null;
        revision = ''; generation++; var serial = generation;
        lock(true); message(label('WR_IOT_FORM_Message27', 'Передавання запиту…'));
        request(paths[mode], data, function (error, reply) {
            data.wr_iot_request_psk = '';
            if (mode !== 'save') { element('iot-password').value = ''; element('iot-password').type = 'password'; }
            if (!error && reply && (reply.error === 'invalid_request' || reply.error === 'unavailable_or_busy')) {
                lock(false);
                message(reply.error === 'invalid_request' ?
                    label('WR_IOT_FORM_Message28', 'Сервер відхилив запит IoT. Перечитайте профіль і перевірте введені поля.') :
                    label('WR_IOT_FORM_Message29', 'Служба запису IoT зайнята або недоступна. Запис не підтверджено.'));
                return;
            }
            if (error || !reply || reply.accepted !== true || !/^[0-9a-f]{32}$/.test(reply.id)) {
                lock(false); message(label('WR_IOT_FORM_Message30', 'Прийняття запиту не підтверджено. Автоматичного повтору немає.')); return;
            }
            message(label('WR_IOT_FORM_Message31', 'Запит у черзі. Очікування результату…')); poll(reply.id, serial, 0, mode, expected);
        });
    }
    root.wrIotConfig = {init: function () {
        element('iot-refresh').onclick = function () { refresh(false); };
        element('iot-action').onchange = updateKey;
        element('iot-enabled').onchange = updateVisibility;
        element('iot-ram').onclick = function () {
            var enabled = element('iot-enabled').checked;
            var toggleOnly = runtimeProfile && enabled !== runtimeProfile.enabled &&
                element('iot-action').value === 'keep' &&
                ['ssid', 'gateway', 'mask', 'first', 'last'].every(function (key) {
                    return element('iot-' + key).value === runtimeProfile[key];
                });
            if (toggleOnly) { submit('toggle', enabled ? 1 : 0); }
            else { submit('ram'); }
        };
        var remove = element('iot-delete');
        if (remove) remove.onclick = function () {
            if (!busy && revision && runtimeProfile &&
                root.confirm(label('WR_IOT_FORM_DeleteConfirm', 'Видалити збережений профіль IoT? Спочатку вимкніть мережу.'))) {
                refresh(false, false, null, undefined, true);
            }
        };
        var commit = element('commit_btn');
        if (commit) {
            commit.disabled = false;
            commit.onclick = function () {
                if (!busy && root.confirm(label('WR_IOT_FORM_Message32', 'Записати збережений профіль IoT у флеш-пам’ять?'))) {
                    refresh(true);
                }
            };
        }
        lock(false); updateKey(); updateVisibility(); refresh(false);
    }};
}(window));
