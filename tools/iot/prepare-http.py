#!/usr/bin/env python3
"""Stage a dedicated IoT CGI candidate; transport is bound separately.

Never invoke in firmware preparation until the complete RC backend and result
path are verified. Pair with prepare-control.py only in a source candidate;
the strong RC activation backend dependency remains deliberately unresolved.
"""
import argparse
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
a = p.parse_args()
local = Path(__file__).parent
root = a.source / 'trunk/user/httpd'
main_path, web_path = root / 'httpd.c', root / 'web_ex.c'
main, web = main_path.read_text(encoding='utf-8'), web_path.read_text(encoding='utf-8')

def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise SystemExit('IoT HTTP candidate anchor changed: ' + anchor[:65])
    return text.replace(anchor, replacement, 1)

if 'wr_iot_http_' in main or 'wr_iot_http_' in web:
    raise SystemExit('IoT HTTP candidate already installed')
main = once(main, '#include <stdio.h>', '''#include <stdio.h>
#if defined(BOARD_WR1200JS)
static int wr_iot_http_post,wr_iot_http_type_count;
static char wr_iot_http_type[128];
int wr_iot_http_is_post(void) { return wr_iot_http_post; }
extern void wr_iot_http_session_reset(void);
const char *wr_iot_http_content_type(void) {
 return wr_iot_http_type_count==1 ? wr_iot_http_type : NULL;
}
#endif
''')
main = once(main, '\tauthorization = boundary = NULL;',
            '\tauthorization = boundary = NULL;\n'
            '#if defined(BOARD_WR1200JS)\n'
            '\twr_iot_http_post=0;wr_iot_http_type_count=0;wr_iot_http_type[0]=0;\n#endif')
main = once(main, '\tlogin_safe = 0;\n\tlogin_timestamp = 0;',
            '\tlogin_safe = 0;\n\tlogin_timestamp = 0;\n'
            '#if defined(BOARD_WR1200JS)\n'
            '\twr_iot_http_session_reset();\n#endif')
header_anchor = '\t\tif (strncasecmp(cur, "Accept-Language:", 16) == 0) {'
main = once(main, header_anchor, '''#if defined(BOARD_WR1200JS)
		/* Independent capture preserves existing multipart boundary parsing. */
		if (strncasecmp(cur, "Content-Type:", 13) == 0) {
			size_t n;char *value=cur+13;
			value+=strspn(value," \\t");n=strcspn(value,"\\r\\n");
			if(wr_iot_http_type_count<2)wr_iot_http_type_count++;
			if(n>0&&n<sizeof(wr_iot_http_type)) {
				memcpy(wr_iot_http_type,value,n);wr_iot_http_type[n]=0;
			} else wr_iot_http_type[0]=0;
		}
#endif
''' + header_anchor)
main = once(main, '\tquery = file;',
            '#if defined(BOARD_WR1200JS)\n\twr_iot_http_post=(method_id==HTTP_METHOD_POST);\n#endif\n\tquery = file;')
handler = (local/'http-handler.inc').read_text(encoding='utf-8').replace(
    '#include "http-request.h"', '#include "wr-iot/http-request.h"', 1)
handler = handler.replace('#include "control-record.h"','#include "wr-iot/control-record.h"',1)
for header in ('http-view-request.h','config-view-json.h','config-view-client.h','http-edit-request.h'):
    handler=handler.replace('#include "'+header+'"','#include "wr-iot/'+header+'"',1)
# 2.4 GHz restart for a new IoT name/password, plus read-only radio progress.
handler += '\n' + (local/'http-radio.inc').read_text(encoding='utf-8')
web = once(web, 'struct mime_handler mime_handlers[] = {',
           '#if defined(BOARD_WR1200JS)\n'+handler + '\n#endif\nstruct mime_handler mime_handlers[] = {')
route = '\t{ "update.cgi*",'
web = once(web, route,
           '#if defined(BOARD_WR1200JS)\n'
           '\t{ "wr_iot_status.cgi", "application/json", no_cache_IE, NULL, wr_iot_http_status_output, 1 },\n'
           '\t{ "wr_iot_token.cgi", "application/json", no_cache_IE, NULL, wr_iot_http_token_output, 1 },\n'
           '\t{ "wr_iot_view.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_view_output, 1 },\n'
           '\t{ "wr_iot_edit_ram.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_edit_ram_output, 1 },\n'
           '\t{ "wr_iot_edit_auto.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_edit_auto_output, 1 },\n'
           '\t{ "wr_iot_edit_save.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_edit_save_output, 1 },\n'
           '\t{ "wr_iot_edit_runtime.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_edit_runtime_output, 1 },\n'
           '\t{ "wr_iot_apply.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_apply_output, 1 },\n'
           '\t{ "wr_iot_config.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_config_output, 1 },\n'
           '\t{ "wr_iot_save_auto.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_save_auto_output, 1 },\n'
           '\t{ "wr_iot_save.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_save_explicit_output, 1 },\n'
           '\t{ "wr_iot_radio_restart.cgi", "application/json", no_cache_IE, wr_iot_http_apply_input, wr_iot_http_radio_restart_output, 1 },\n'
           '\t{ "wr_iot_radio_state.cgi", "application/json", no_cache_IE, NULL, wr_iot_http_radio_state_output, 1 },\n'
           '\t{ "wr_iot_result.cgi", "application/json", no_cache_IE, NULL, wr_iot_http_result_output, 1 },\n#endif\n' + route)
validation = root/'shared-wifi/validate.h'
expected = (local.parent/'shared-wifi/validate.h').read_bytes()
if validation.is_symlink() or (root/'shared-wifi').is_symlink():
    raise SystemExit('Refusing linked shared Wi-Fi validation destination')
if validation.exists() and validation.read_bytes() != expected:
    raise SystemExit('Existing shared Wi-Fi validation differs; preserve it')
header_names = ('http-form.h','http-request.h','control-record.h','control-record-common.h','config-edit-record.h','config-edit.h','saved-config.h',
                'request.h','subnet.h','types.h','http-view-request.h','config-view-json.h','config-view-client.h','config-view.h','http-edit-request.h')
headers = root/'wr-iot'
if headers.is_symlink():
    raise SystemExit('Refusing linked IoT HTTP header directory')
for name in header_names:
    destination = headers/name
    if destination.is_symlink():
        raise SystemExit('Refusing linked IoT HTTP header: ' + name)
    if destination.exists() and destination.read_bytes() != (local/name).read_bytes():
        raise SystemExit('Existing IoT HTTP header differs; preserve it: ' + name)
# Candidate-only device map and interface status, when the WR hooks are staged.
radio_path = root / 'ralink.c'
if 'wr_device_iot_addresses' in web:
    radio = radio_path.read_text(encoding='utf-8')
    if 'wr_device_print_iot_status' not in radio:
        raise SystemExit('IoT device status hooks must be staged together')
    enable_status = '#define WR_DEVICE_IOT_STATUS 1\n'
    radio = enable_status + radio
    web = enable_status + web
# All collision checks precede the first write to the source tree.
headers.mkdir(exist_ok=True)
for name in header_names:
    (headers/name).write_bytes((local/name).read_bytes())
(root/'shared-wifi').mkdir(exist_ok=True)
validation.write_bytes(expected)
if 'wr_device_iot_addresses' in web:
    radio_path.write_text(radio, encoding='utf-8')
main_path.write_text(main,encoding='utf-8')
web_path.write_text(web,encoding='utf-8')
print('Prepared authenticated IoT CGI candidate; RC transport/result backend still required')
