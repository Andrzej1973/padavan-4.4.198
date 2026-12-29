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
		const char *mtu = websGetVar(wp, "wg2_mtu", "1420");
		const char *port = websGetVar(wp, "wg2_port", "");
		const char *endpoint = websGetVar(wp, "wg2_endpoint", "");
		const char *access = websGetVar(wp, "wg2_access", "internet");
		const char *dns = websGetVar(wp, "wg2_client_dns", nvram_safe_get("wg2_client_dns"));
		const char *router_dns = websGetVar(wp, "wg2_router_dns",
		                                  nvram_match("wg2_router_dns", "1") ? "1" : "0");
		const char *label;
		size_t length;
		int result;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strcmp(enabled, "0") && strcmp(enabled, "1")) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (strcmp(access, "internet") && strcmp(access, "full") &&
		    strcmp(access, "lan") && strcmp(access, "none")) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (*port && (strlen(port) > 5 || port[0] == '0' ||
		    strspn(port, "0123456789") != strlen(port) || atoi(port) > 65535)) {
			websWrite(wp, "invalid");
			return 0;
		}
		if (strlen(endpoint) > 253 ||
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
		if (strlen(address) > 18 || strspn(address, "0123456789./") != strlen(address)) {
			websWrite(wp, "invalid");
			return 0;
		}
		result = eval("/usr/bin/wg2-server.sh", "apply-settings", enabled, address,
		              port, mtu, endpoint, access, dns, router_dns);
		websWrite(wp, result == 0 ? "applied" : result == 2 ? "invalid" :
		          result == 3 ? "busy" : result == 4 ? "restored" :
		          result == 5 ? "restore_failed" : "save_failed");
		return 0;
	}
	else if (!strcmp(value, " AddWG2Peer ") || !strcmp(value, " EditWG2Peer "))
	{
		char *peer = websGetVar(wp, "wg2_peer_address", "");
		char *key = websGetVar(wp, "wg2_peer_public_key", "");
		char *name = websGetVar(wp, "wg2_peer_name", "");
		char *original = websGetVar(wp, "wg2_peer_original_key", "");
		int edit = !strcmp(value, " EditWG2Peer ");

		if (!get_login_safe() || get_ap_mode())
			return 0;
		if (strlen(peer) > 15 || (strlen(key) != 44 && (edit || *key || !*name)) || strlen(name) > 32 ||
		    (edit && strlen(original) != 44) ||
		    (edit ? eval("/usr/bin/wg2-server.sh", "edit-peer",
		                 nvram_safe_get("wg2_address"), peer, key, name, original)
		          : eval("/usr/bin/wg2-server.sh", *key ? "add-peer" : "generate-peer",
		                 nvram_safe_get("wg2_address"), peer, key, name)) != 0)
			websWrite(wp, "peer_rejected");
		else if (nvram_match("nvram_manual", "0") &&
		         eval("/sbin/mtd_storage.sh", "save") != 0)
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
		else if (nvram_match("nvram_manual", "0") &&
		         eval("/sbin/mtd_storage.sh", "save") != 0)
			websWrite(wp, "save_failed");
		else
			websWrite(wp, "saved");
		return 0;
	}
	else if (!strcmp(value, " WG2PeerExportKey "))
	{
#if defined(SUPPORT_HTTPS)
		extern int http_is_ssl;
		const char *key = websGetVar(wp, "wg2_peer_public_key", "");
		char command[128], reply[46] = {0};
		FILE *fp;
		size_t length;

		if (!http_is_ssl || !get_login_safe() || get_ap_mode() ||
		    strlen(key) != 44 || key[43] != '=' ||
		    strspn(key, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") != 43)
			return 0;
		snprintf(command, sizeof(command), "/usr/bin/wg2-server.sh peer-export-key '%s'", key);
		fp = popen(command, "r");
		if (!fp)
			return 0;
		length = fread(reply, 1, sizeof(reply), fp);
		if (pclose(fp) == 0 && length == 45 && reply[44] == '\n' && reply[43] == '=' &&
		    strspn(reply, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/") == 43) {
			reply[44] = 0;
			websWrite(wp, "%s", reply);
		}
#endif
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
	else if (!strcmp(value, " ListWG2Peers ") || !strcmp(value, " ListWG2PeerAccounts ") ||
	         !strcmp(value, " WG2PeerHandshakes ") || !strcmp(value, " WG2PeerEndpoints "))
	{
		FILE *fp;
		char peers[4096];
		size_t length;
		int status;

		if (!get_login_safe() || get_ap_mode())
			return 0;
		fp = popen(!strcmp(value, " ListWG2Peers ") ? "/usr/bin/wg2-server.sh list-peers" :
		           !strcmp(value, " ListWG2PeerAccounts ") ? "/usr/bin/wg2-server.sh list-peer-accounts" :
		           !strcmp(value, " WG2PeerEndpoints ") ? "/usr/bin/wg-standard show wg2 endpoints" :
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
			const char *dns = nvram_safe_get("wg2_client_dns");
			if (strlen(dns) > 66 || strspn(dns, "0123456789., ") != strlen(dns))
				dns = "";
			websWrite(wp, "{\"state\":\"%s\",\"enabled\":%d,\"address\":\"%s\",\"port\":%u,\"mtu\":%d,\"endpoint\":\"%s\",\"access\":\"%s\",\"dns\":\"%s\",\"router_dns\":%d,\"handshake\":%lld}",
			          state, nvram_get_int("wg2_enable") == 1, address, port, nvram_get_int("wg2_mtu"), endpoint, nvram_match("wg2_access", "full") ? "full" :
			          nvram_match("wg2_access", "lan") ? "lan" :
			          nvram_match("wg2_access", "none") ? "none" : "internet", dns,
			          nvram_match("wg2_router_dns", "1"), handshake);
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
#if defined(SUPPORT_HTTPS)
		extern int http_is_ssl;
		if (!http_is_ssl || !get_login_safe() || !*common_name)
			return 0;
#else
		return 0;
#endif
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
