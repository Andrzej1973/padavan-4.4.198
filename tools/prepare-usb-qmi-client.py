#!/usr/bin/env python3
"""Stage the pinned Nilabsent uqmi client on kernels with raw-IP support."""
import argparse
from pathlib import Path
import lzma
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sdk", type=Path)
parser.add_argument("donor", type=Path)
args = parser.parse_args()
kernel = args.sdk / "trunk/linux-4.4.x/drivers/net/usb/qmi_wwan.c"
if "DEVICE_ATTR_RW(raw_ip)" not in kernel.read_text(encoding="utf-8"):
    print("Keeping the SDK uqmi client on the legacy QMI driver")
    raise SystemExit(0)

target = args.sdk / "trunk/user/uqmi"
source = args.donor / "trunk/user/uqmi"
sdk_commands = (target / "commands.h").read_text(encoding="utf-8")
donor_commands = (source / "commands.h").read_text(encoding="utf-8")
wda_commands = (source / "commands-wda.h").read_text(encoding="utf-8")
wds_commands = (source / "commands-wds.h").read_text(encoding="utf-8")
if ("ctl_set_data_format, set-data-format" not in sdk_commands
        or "ctl_set_data_format, set-data-format" not in donor_commands
        or "wda-get-data-format" not in wda_commands
        or "wda-set-data-format" not in wda_commands
        or "get-current-settings" not in wds_commands):
    raise SystemExit("Unexpected SDK or donor QMI commands")

wds_file = source / "commands-wds.c"
wds = wds_file.read_text(encoding="utf-8")
wds = "#include <stdio.h>\n" + wds
handle = """	if (res.set.packet_data_handle)
		blobmsg_add_u32(&status, NULL, res.data.packet_data_handle);"""
settings = "	qmi_parse_wds_get_current_settings_response(msg, &res);"
if wds.count(handle) != 1 or wds.count(settings) != 1:
    raise SystemExit("Unexpected QMI start or settings response handler")
# Preserve the SDK rc session handle contract for existing Ethernet modems.
wds = wds.replace(handle, """	if (res.set.packet_data_handle) {
		FILE *fp = fopen("/tmp/qmi-handle", "w");
		if (fp) {
			fprintf(fp, "%u", res.data.packet_data_handle);
			fclose(fp);
		}
		blobmsg_add_u32(&status, NULL, res.data.packet_data_handle);
	}""")
# Supply a fixed-width IPv4 record to rc without adding a JSON dependency.
# Normal CLI consumers keep the upstream output.
wds = wds.replace(settings, settings + r"""
	if (getenv("PADAVAN_QMI_IPV4") && res.set.ipv4_address &&
	    res.set.ipv4_gateway_subnet_mask && res.set.ipv4_gateway_address) {
		printf("PADAVAN_IPV4 %08x %08x %08x %08x %08x\n",
		       res.data.ipv4_address, res.data.ipv4_gateway_subnet_mask,
		       res.data.ipv4_gateway_address,
		       res.set.primary_ipv4_dns_address ? res.data.primary_ipv4_dns_address : 0,
		       res.set.secondary_ipv4_dns_address ? res.data.secondary_ipv4_dns_address : 0);
		return;
	}""")
commands = (source / "commands.c").read_text(encoding="utf-8")
cid = "\tprintf(\"%d\\n\", qmi_service_get_client_id(qmi, svc));"
if '"/tmp/qmi-client-id"' not in commands:
    if commands.count(cid) != 1:
        raise SystemExit("Unexpected QMI client ID response handler")
    commands = commands.replace(cid, r"""	int client_id = qmi_service_get_client_id(qmi, svc);
	FILE *fp = fopen("/tmp/qmi-client-id", "w");
	if (fp) {
		fprintf(fp, "%d", client_id);
		fclose(fp);
	}
	printf("%d\n", client_id);""")

wda = (source / "commands-wda.c").read_text(encoding="utf-8")
wda_result = '	blobmsg_add_string(&status, NULL, name);'
if wda.count(wda_result) != 1:
    raise SystemExit("Unexpected QMI data format response handler")
wda = "#include <stdio.h>\n#include <stdlib.h>\n" + wda.replace(
    wda_result,
    r'''	if (getenv("PADAVAN_QMI_FORMAT") && res.set.link_layer_protocol &&
	    res.data.link_layer_protocol == QMI_WDA_LINK_LAYER_PROTOCOL_RAW_IP) {
		puts("PADAVAN_RAW_IP");
		return;
	}
''' + wda_result,
)

patch_root = Path(__file__).resolve().parents[1] / ".internal/firmware/overlay/padavan-4.4"
for name in ("rm500q-qmi-candidate.patch.xz", "rm520n-qmi-candidate.patch.xz"):
    subprocess.run(["patch", "-p1", "--fuzz=0", "--batch", "--forward"],
                   input=lzma.decompress((patch_root / "ports/linux-4.4.302" / name).read_bytes()),
                   cwd=kernel.parents[3], check=True)
subprocess.run(["patch", "-p1", "--fuzz=0", "--batch", "--forward"],
               input=lzma.decompress((patch_root / "usb-modem-quectel-raw-ip.patch.xz").read_bytes()),
               cwd=args.sdk, check=True)
shutil.copytree(source, target, dirs_exist_ok=True)
(target / "commands-wds.c").write_text(wds, encoding="utf-8")
(target / "commands.c").write_text(commands, encoding="utf-8")
(target / "commands-wda.c").write_text(wda, encoding="utf-8")
print("Staged the pinned uqmi client with CTL, WDA and WDS settings support")
