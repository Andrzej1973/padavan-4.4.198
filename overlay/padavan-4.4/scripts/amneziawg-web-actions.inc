#if defined(APP_AMNEZIAWG)
#if defined(BOARD_WR1200JS)
	else if (!strcmp(value, " InitWG2Server "))
	{
		char *port = websGetVar(wp, "wg2_port", "");
		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strlen(port) > 5 || eval("/usr/bin/wg2-server.sh", "init", port) != 0)
			websWrite(wp, "init_failed");
		else if (eval("/sbin/mtd_storage.sh", "save") != 0)
			websWrite(wp, "save_failed");
		else
			websWrite(wp, "created");
		return 0;
	}
	else if (!strcmp(value, " RotateWG2Key "))
	{
		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (nvram_get_int("wg2_enable") == 1)
			websWrite(wp, "enabled");
		else
			websWrite(wp, eval("/usr/bin/wg2-server.sh", "rotate-key") == 0 ?
			          "rotated" : "failed");
		return 0;
	}
	else if (!strcmp(value, " ApplyWG2Server "))
	{
		const char *enabled = websGetVar(wp, "wg2_enable", "");
		char *address = websGetVar(wp, "wg2_address", "");
		char old_address[19];
		const char *mtu = websGetVar(wp, "wg2_mtu", "1420");
		char old_mtu[16];
		const char *port = websGetVar(wp, "wg2_port", "");
		char old_port[6];
		const char *endpoint = websGetVar(wp, "wg2_endpoint", "");
		char old_endpoint[254];
		const char *access = websGetVar(wp, "wg2_access", "internet");
		const char *old_access = nvram_match("wg2_access", "full") ? "full" : "internet";
		const char *label;
		size_t length;
		int address_changed = 0;
		int old_enabled;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strcmp(enabled, "0") && strcmp(enabled, "1")) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (strcmp(access, "internet") && strcmp(access, "full")) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (*port && (strlen(port) > 5 || port[0] == '0' ||
		    strspn(port, "0123456789") != strlen(port) || atoi(port) > 65535)) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (strlen(endpoint) >= sizeof(old_endpoint) ||
		    strspn(endpoint, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.-") != strlen(endpoint)) {
			websWrite(wp, "invalid");
			return 0;
		}
		for (label = endpoint; *label; label += length + 1) {
			length = strcspn(label, ".");
			if (!length || length > 63 || label[0] == '-' || label[length - 1] == '-' ||
			    (label[length] && !label[length + 1])) {
				websWrite(wp, "invalid");
				return 0;
			}
			if (!label[length])
				break;
		}
		snprintf(old_endpoint, sizeof(old_endpoint), "%s", nvram_safe_get("wg2_endpoint"));
		snprintf(old_port, sizeof(old_port), "%s", nvram_safe_get("wg2_port"));
		if (strlen(mtu) != 4 || strspn(mtu, "0123456789") != 4 ||
		    atoi(mtu) < 1000 || atoi(mtu) > 1420) {
			websWrite(wp, "invalid");
			return 0;
		}
		snprintf(old_mtu, sizeof(old_mtu), "%d", nvram_get_int("wg2_mtu"));
		if (*enabled == '1') {
			if (strlen(address) >= sizeof(old_address) ||
			    eval("/usr/bin/wg2-server.sh", "validate", address, port) != 0) {
				websWrite(wp, "invalid");
				return 0;
			}
			if (snprintf(old_address, sizeof(old_address), "%s",
			             nvram_safe_get("wg2_address")) >= (int)sizeof(old_address)) {
				websWrite(wp, "save_failed");
				return 0;
			}
			address_changed = strcmp(old_address, address) != 0;
			if (address_changed && nvram_set("wg2_address", address) != 0) {
				websWrite(wp, "save_failed");
				return 0;
			}
		}
		old_enabled = nvram_get_int("wg2_enable") == 1;
		if ((*enabled == '1' && nvram_set("wg2_port", port) != 0) ||
		    nvram_set("wg2_mtu", mtu) != 0 || nvram_set("wg2_endpoint", endpoint) != 0 ||
		    nvram_set("wg2_access", access) != 0 || nvram_set("wg2_enable", enabled) != 0) {
			nvram_set("wg2_access", old_access);
			nvram_set("wg2_endpoint", old_endpoint);
			nvram_set("wg2_port", old_port);
			nvram_set("wg2_mtu", old_mtu);
			if (address_changed && nvram_set("wg2_address", old_address) != 0)
				logmessage("WireGuard wg2", "Failed to restore prior address");
			websWrite(wp, "save_failed");
			return 0;
		}
		if (nvram_get_int("nvram_manual") != 1 && nvram_commit() != 0) {
			int restored = nvram_set("wg2_enable", old_enabled ? "1" : "0");
			if (nvram_set("wg2_mtu", old_mtu) != 0) restored = -1;
			if (nvram_set("wg2_port", old_port) != 0) restored = -1;
			if (nvram_set("wg2_endpoint", old_endpoint) != 0) restored = -1;
			if (nvram_set("wg2_access", old_access) != 0) restored = -1;
			if (address_changed && nvram_set("wg2_address", old_address) != 0)
				restored = -1;
			logmessage("WireGuard wg2", restored == 0 ?
			           "Commit failed; restored previous RAM settings" :
			           "Commit failed; RAM settings could not be fully restored");
			websWrite(wp, "save_failed");
			return 0;
		}
		notify_rc("apply_wg2_server");
		websWrite(wp, "queued");
		return 0;
	}
	else if (!strcmp(value, " AddWG2Peer "))
	{
		char *peer = websGetVar(wp, "wg2_peer_address", "");
		char *key = websGetVar(wp, "wg2_peer_public_key", "");

		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strlen(peer) > 15 || strlen(key) != 44 ||
		    eval("/usr/bin/wg2-server.sh", "add-peer",
		         nvram_safe_get("wg2_address"), peer, key) != 0)
			websWrite(wp, "peer_rejected");
		else if (eval("/sbin/mtd_storage.sh", "save") != 0)
			websWrite(wp, "save_failed");
		else
			websWrite(wp, "saved");
		return 0;
	}
	else if (!strcmp(value, " RemoveWG2Peer "))
	{
		char *key = websGetVar(wp, "wg2_peer_public_key", "");

		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strlen(key) != 44 ||
		    eval("/usr/bin/wg2-server.sh", "remove-peer", key) != 0)
			websWrite(wp, "peer_rejected");
		else if (eval("/sbin/mtd_storage.sh", "save") != 0)
			websWrite(wp, "save_failed");
		else
			websWrite(wp, "saved");
		return 0;
	}
	else if (!strcmp(value, " WG2PeerExportInfo "))
	{
		const char *key = websGetVar(wp, "wg2_peer_public_key", "");
		const char *address;
		char command[128], reply[96];
		FILE *fp;
		size_t length;
		int valid;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		address = nvram_safe_get("wg2_address");
		/* Restrict both shell arguments to literal address/key characters. */
		if (!*address || strlen(address) > 18 ||
		    strspn(address, "0123456789./") != strlen(address) ||
		    strlen(key) != 44 || key[43] != '=' ||
		    strspn(key, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") != 43)
			return 0;
		snprintf(command, sizeof(command), "/usr/bin/wg2-server.sh peer-export-info '%s' '%s'", address, key);
		fp = popen(command, "r");
		if (!fp)
			return 0;
		length = fread(reply, 1, sizeof(reply), fp);
		valid = !ferror(fp) && length > 0 && length < sizeof(reply);
		if (pclose(fp) == 0 && valid)
			websWrite(wp, "%.*s", (int)length, reply);
		return 0;
	}
	else if (!strcmp(value, " ListWG2Peers ") || !strcmp(value, " WG2PeerHandshakes "))
	{
		FILE *fp;
		char peers[4096];
		size_t length;
		int status;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		fp = popen(!strcmp(value, " ListWG2Peers ") ? "/usr/bin/wg2-server.sh list-peers" :
		           "/usr/bin/wg2-server.sh peer-handshakes", "r");
		if (!fp)
			return 0;
		length = fread(peers, 1, sizeof(peers), fp);
		if (length == sizeof(peers)) {
			/* Drain the pipe before waiting for a producer with more output. */
			while (fgetc(fp) != EOF)
				;
		}
		if (ferror(fp))
			length = sizeof(peers);
		status = pclose(fp);
		if (status == 0 && length < sizeof(peers))
			websWrite(wp, "ok\n%.*s", (int)length, peers);
		return 0;
	}
	else if (!strcmp(value, " WG2ServerPublicKey "))
	{
		FILE *fp;
		char key[47];
		size_t length;
		int status;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		fp = popen("/usr/bin/wg2-server.sh public-key", "r");
		if (!fp)
			return 0;
		length = fread(key, 1, sizeof(key), fp);
		status = pclose(fp);
		if (status == 0 && length == 45 && key[44] == '\n' && key[43] == '=') {
			key[43] = '\0';
			if (strspn(key, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") == 43)
				websWrite(wp, "%s=", key);
		}
		return 0;
	}
	else if (!strcmp(value, " WG2ServerStatus "))
	{
		if (get_login_safe() && !get_ap_mode()) {
			int status = eval("/usr/bin/wg2-server.sh", "status");
			const char *state = "unverified";
			if (status == 0)
				state = "active";
			else if (status == 4)
				state = "stopped";
			else if (status == 3)
				state = "busy";
			const char *address = nvram_safe_get("wg2_address");
			if (strlen(address) > 18 || strspn(address, "0123456789./") != strlen(address))
				address = "";
			unsigned int port = 0;
			FILE *profile = popen("/usr/bin/wg2-server.sh configured-port", "r");
			if (profile) {
				char line[16], end;
				int valid = fgets(line, sizeof(line), profile) &&
				            sscanf(line, "%5u%c", &port, &end) == 2 &&
				            end == '\n' && port > 0 && port <= 65535;
				if (pclose(profile) != 0 || !valid)
					port = 0;
			}
			long long handshake = -1;
			if (status == 0) {
				FILE *report = popen("/usr/bin/wg2-server.sh handshakes", "r");
				if (report) {
					char line[48], end;
					unsigned long long stamp;
					int valid = fgets(line, sizeof(line), report) &&
					            fgets(line, sizeof(line), report) &&
					            sscanf(line, "latest_handshake=%12llu%c", &stamp, &end) == 2 &&
					            end == '\n' && stamp <= 253402300799ULL;
					if (pclose(report) == 0 && valid)
						handshake = (long long)stamp;
				}
			}
			const char *endpoint = nvram_safe_get("wg2_endpoint");
			if (strlen(endpoint) > 253 ||
			    strspn(endpoint, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.-") != strlen(endpoint))
				endpoint = "";
			websWrite(wp, "{\"state\":\"%s\",\"enabled\":%d,\"address\":\"%s\",\"port\":%u,\"mtu\":%d,\"endpoint\":\"%s\",\"access\":\"%s\",\"handshake\":%lld}",
			          state, nvram_get_int("wg2_enable") == 1, address, port, nvram_get_int("wg2_mtu"), endpoint, nvram_match("wg2_access", "full") ? "full" : "internet", handshake);
		}
		return 0;
	}
#endif
	else if (!strcmp(value, " wg_action "))
	{
		FILE *fp;
		char command[256], result[256] = {0};
		char *action = websGetVar(wp, "action", "");
		char *privkey = websGetVar(wp, "privkey", "");
		int status;
		if (!get_login_safe())
			return 0;
		if (!strcmp(action, "genkey"))
			snprintf(command, sizeof(command), "/usr/bin/awg genkey");
		else if (!strcmp(action, "genpsk"))
			snprintf(command, sizeof(command), "/usr/bin/awg genpsk");
		else if (!strcmp(action, "pubkey")) {
			/* A WG key is 43 base64 characters followed by '='.
			 * Validate before including it in the fixed shell command. */
			if (strlen(privkey) != 44 || privkey[43] != '=' ||
			    strspn(privkey, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") != 43)
				return 0;
			snprintf(command, sizeof(command),
				 "printf '%%s\\n' '%s' | /usr/bin/awg pubkey", privkey);
		} else
			return 0;
		fp = popen(command, "r");
		if (!fp)
			return 0;
		if (!fgets(result, sizeof(result), fp))
			result[0] = '\0';
		status = pclose(fp);
		result[strcspn(result, "\r\n")] = '\0';
		if (status == 0 && strlen(result) == 44 && result[43] == '=' &&
		    strspn(result, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") == 43)
			websWrite(wp, "%s", result);
		return 0;
	}
	else if (!strcmp(value, " ExportWGConf "))
	{
		char *common_name = websGetVar(wp, "common_name", "");
		char directory[] = "/tmp/wr-vpn-export-XXXXXX";
		char path[sizeof(directory) + sizeof("/client.conf")];
		if (!get_login_safe() || !*common_name)
			return 0;
		if (!mkdtemp(directory))
			return 0;
		snprintf(path, sizeof(path), "%s/client.conf", directory);
		if (eval("/usr/bin/wgs.sh", "export", common_name, path) == 0)
			do_file(path, wp);
		unlink(path);
		rmdir(directory);
		return 0;
	}
#endif
