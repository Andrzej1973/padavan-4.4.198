<!DOCTYPE html>
<html>
<head>
<title><#Web_Title#> - <#menu2#></title>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<meta http-equiv="Pragma" content="no-cache">
<meta http-equiv="Expires" content="-1">

<link rel="shortcut icon" href="images/favicon.ico">
<link rel="icon" href="images/favicon.png">
<link rel="stylesheet" type="text/css" href="/bootstrap/css/bootstrap.min.css">
<link rel="stylesheet" type="text/css" href="/bootstrap/css/main.css">
<link rel="stylesheet" type="text/css" href="/bootstrap/css/engage.itoggle.css">

<script type="text/javascript" src="/jquery.js"></script>
<script type="text/javascript" src="/bootstrap/js/bootstrap.min.js"></script>
<script type="text/javascript" src="/bootstrap/js/engage.itoggle.min.js"></script>
<script type="text/javascript" src="/state.js"></script>
<script type="text/javascript" src="/general.js"></script>
<script type="text/javascript" src="/itoggle.js"></script>
<script type="text/javascript" src="/popup.js"></script>
<script type="text/javascript" src="/help.js"></script>
<script type="text/javascript" src="/qrcode.min.js"></script>
<script>
var $j = jQuery.noConflict();

$j(document).ready(function() {
	init_itoggle('vpns_enable', change_vpns_enabled);
});

</script>
<script>

lan_ipaddr_x = '<% nvram_get_x("", "lan_ipaddr"); %>';
lan_netmask_x = '<% nvram_get_x("", "lan_netmask"); %>';
vpn_ipvnet_x = '<% nvram_get_x("", "vpns_vnet"); %>';
vpn_ipvuse_x = '<% nvram_get_x("", "vpns_vuse"); %>';
fw_enable_x = '<% nvram_get_x("", "fw_enable_x"); %>';
dhcp_enable_x = '<% nvram_get_x("", "dhcp_enable_x"); %>';
ip6_service = '<% nvram_get_x("", "ip6_service"); %>';

var ACLList = [<% get_nvram_list("LANHostConfig", "VPNSACLList", "vpns_pass_x"); %>];

<% login_state_hook(); %>
<% openssl_util_hook(); %>
<% openvpn_srv_cert_hook(); %>

var vpn_clients = [];

var wg2SettingsLoaded = false;
var wg2ProfileReady = false;

function selectWg2Hash(){
    var links = document.querySelectorAll('#wg2_tabs a');
    for (var i = 0; i < links.length; i++) {
        if (links[i].getAttribute('href') === window.location.hash) {
            selectWg2Section(links[i], links[i].getAttribute('aria-controls'));
            return;
        }
    }
    selectWg2Section(links[0], 'wg2_settings');
}

function selectWg2Section(button, section){
    var buttons = document.querySelectorAll('#wg2_tabs a');
    for (var i = 0; i < buttons.length; i++) {
        var active = buttons[i] === button;
        buttons[i].parentNode.className = active ? 'active' : '';
        if (active) buttons[i].setAttribute('aria-current', 'true');
        else buttons[i].removeAttribute('aria-current');
        document.getElementById(buttons[i].getAttribute('aria-controls')).hidden = !active;
    }
    if (section === 'wg2_connected') refreshWg2Peers();
    if (section === 'wg2_accounts') listWg2Peers();
}
function refreshWg2Peers(){
    var button = document.getElementById('wg2_refresh_peers');
    var output = document.getElementById('wg2_connected_list');
    var rows = document.getElementById('wg2_connected_rows');
    if (button.disabled) return;
    button.disabled = true;
    rows.textContent = '';
    output.textContent = '<#WG2Busy#>';

    function read(action){
        return $j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:5000,
            data:{action_mode:action}});
    }
    function parse(value){
        if (typeof value !== 'string' || value.indexOf('ok\n') !== 0) return null;
        var body = value.slice(3).trim();
        return body ? body.split('\n').map(function(line){return line.split('\t');}) : [];
    }
    var saved;
    read(' ListWG2Peers ').then(function(value){
        saved = parse(value);
        // Both CGI actions take the same nonblocking wg2 lock.
        if (saved && saved.length) return read(' WG2PeerHandshakes ');
    })
    .done(function(value){
        var handshakes = parse(value);
        if (!saved) {
            output.textContent = '<#WG2Unverified#>';
            return;
        }
        var key = /^[A-Za-z0-9+/]{43}=$/;
        var byKey = Object.create(null);
        (handshakes || []).forEach(function(pair){
            if (pair.length === 2 && key.test(pair[0]) && /^\d{1,12}$/.test(pair[1]))
                byKey[pair[0]] = Number(pair[1]);
        });
        var now = Math.floor(Date.now() / 1000);
        saved.forEach(function(peer){
            if (peer.length !== 2 || !/^\d{1,3}(?:\.\d{1,3}){3}\/32$/.test(peer[0]) ||
                !key.test(peer[1])) return;
            var stamp = byKey[peer[1]];
            var valid = stamp > 0 && stamp <= now;
            var status = '<#WG2Unverified#>';
            if (stamp === 0) status = '<#WG2NoHandshake#>';
            else if (valid) status = now - stamp <= 300 ? '<#WG2FreshHandshake#>' : '<#WG2OldHandshake#>';
            var row = rows.insertRow(-1);
            var cell = row.insertCell(-1);
            cell.textContent = peer[1].slice(0, 10) + '…' + peer[1].slice(-6);
            cell.title = peer[1];
            row.insertCell(-1).textContent = peer[0].slice(0, -3);
            row.insertCell(-1).textContent = valid ? new Date(stamp * 1000).toLocaleString() : '—';
            row.insertCell(-1).textContent = status;
        });
        output.textContent = rows.rows.length ? '' : '<#Nodata#>';
    })
    .fail(function(){output.textContent = '<#WG2Unverified#>';})
    .always(function(){button.disabled = false;});
}

function wg2OptionEnabled(id){
    return document.getElementById(id).getAttribute('aria-checked') === 'true';
}
function toggleWg2Option(button){
    var enabled = !wg2OptionEnabled(button.id);
    button.setAttribute('aria-checked', String(enabled));
    if (button.id === 'wg2_full_tunnel' || button.id === 'wg2_router_dns') {
        clearWg2Export();
    }
}

var wg2SavedClientDns = '';
var wg2SavedRouterDns = false;
function validWg2ClientDns(dns){
    if (!dns) return true;
    var servers = dns.split(',');
    return dns.length <= 66 && servers.length <= 4 && servers.every(function(server){
        var ip = server.trim();
        var parts = ip.split('.');
        return /^([0-9]{1,3}\.){3}[0-9]{1,3}$/.test(ip) &&
            parts.every(function(part){return +part <= 255 && String(+part) === part;}) &&
            +parts[0] > 0 && +parts[0] !== 127 && +parts[0] < 224;
    });
}

function wg2AddressCidr(){
    return document.getElementById('wg2_address').value.trim() + '/' +
        document.getElementById('wg2_prefix').value;
}

function copyWg2PublicKey(){
    var output = document.getElementById('wg2_public_key');
    if (!/^[A-Za-z0-9+/]{43}=$/.test(output.value)) return;
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(output.value).catch(selectKey);
    } else {
        selectKey();
    }
    function selectKey(){
        output.select();
        document.execCommand('copy');
    }
}

function updateWg2AddressSummary(){
    var match = /^(\d{1,3}(?:\.\d{1,3}){3})\/(\d{1,2})$/.exec(
        wg2AddressCidr());
    var valid = match && Number(match[2]) >= 1 && Number(match[2]) <= 32 &&
        match[1].split('.').every(function(part){return Number(part) <= 255;});
    var network = '—';
    var pool = [];
    if (valid) {
        var prefix = Number(match[2]);
        network = match[1].split('.').map(function(part, index){
            var bits = Math.max(0, Math.min(8, prefix - index * 8));
            var block = Math.pow(2, 8 - bits);
            return Math.floor(Number(part) / block) * block;
        }).join('.');
        if (prefix < 31) {
            var toNumber = function(ip) {
                return ip.split('.').reduce(function(value, part) { return value * 256 + Number(part); }, 0);
            };
            var toAddress = function(value) {
                return [24, 16, 8, 0].map(function(bits) { return (value >>> bits) & 255; }).join('.');
            };
            var start = toNumber(network) + 1;
            var end = start + Math.pow(2, 32 - prefix) - 3;
            var server = toNumber(match[1]);
            [[start, server - 1], [server + 1, end]].forEach(function(range) {
                var first = Math.max(start, range[0]);
                var last = Math.min(end, range[1]);
                if (first <= last) pool.push(toAddress(first) + (first < last ? ' ~ ' + toAddress(last) : ''));
            });
        }
    }
    document.getElementById('wg2_network').textContent = network;
    document.getElementById('wg2_server_ip').textContent = valid ? match[1] : '—';
    document.getElementById('wg2_client_pool').textContent = pool.join(', ') || '—';
}

function refreshWg2Status(){
	var button = document.getElementById('wg2_status_refresh');
	var status = document.getElementById('wg2_server_status');
	var apply = document.getElementById('wg2_apply');
	if (button.disabled)
		return;
	var states = {active:'<#WG2Active#>', stopped:'<#WG2Stopped#>',
		busy:'<#WG2Busy#>', unverified:'<#WG2Unverified#>'};
	button.disabled = apply.disabled = true;
	$j.ajax({url:'/apply.cgi', type:'POST', dataType:'json', timeout:5000,
		data:{action_mode:' WG2ServerStatus '}})
	.done(function(value){
		if (!value) {
			status.textContent = states.unverified;
			return;
		}
		status.textContent = Object.prototype.hasOwnProperty.call(states, value.state) ?
			states[value.state] : states.unverified;
		var port = document.getElementById('wg2_port');
		if (typeof value.port === 'number' && value.port > 0 && value.port <= 65535) {
			if (!wg2SettingsLoaded || !wg2ProfileReady) port.value = String(value.port);
			wg2ProfileReady = true;
		}
		document.getElementById('wg2_init').hidden = wg2ProfileReady;
		document.getElementById('wg2_private_key_indicator').value = wg2ProfileReady ? '\u2022'.repeat(12) : '';
		if (wg2ProfileReady && !document.getElementById('wg2_public_key').value)
			readWg2PublicKey();
		document.getElementById('wg2_last_handshake').textContent =
			typeof value.handshake === 'number' && value.handshake > 0 ?
				new Date(value.handshake * 1000).toLocaleString() :
				value.handshake === 0 ? '<#Nodata#>' : '<#WG2Unverified#>';
		if (!wg2SettingsLoaded && (value.enabled === 0 || value.enabled === 1) &&
		    typeof value.address === 'string') {
			document.getElementById('wg2_enable').setAttribute('aria-checked', String(value.enabled === 1));
			var cidr = (value.address || '192.168.31.1/24').split('/');
			document.getElementById('wg2_address').value = cidr[0];
			document.getElementById('wg2_prefix').value = cidr[1];
			document.getElementById('wg2_prefix').disabled = false;
			updateWg2AddressSummary();
			document.getElementById('wg2_enable').disabled = false;
			document.getElementById('wg2_address').disabled = false;
			document.getElementById('wg2_mtu').value = value.mtu >= 1000 && value.mtu <= 1420 ? value.mtu : 1420;
			document.getElementById('wg2_endpoint').value = typeof value.endpoint === 'string' ? value.endpoint : '';
			wg2SavedClientDns = typeof value.dns === 'string' && validWg2ClientDns(value.dns) ? value.dns : '';
			document.getElementById('wg2_dns').value = wg2SavedClientDns;
			wg2SavedRouterDns = value.router_dns === 1;
			var routerDnsInput = document.getElementById('wg2_router_dns');
			routerDnsInput.setAttribute('aria-checked', String(wg2SavedRouterDns));
			routerDnsInput.disabled = false;
			var accessInput = document.getElementById('wg2_access');
			accessInput.value = ['full', 'lan', 'internet', 'none'].indexOf(value.access) >= 0 ? value.access : 'none';
			accessInput.disabled = false;
			wg2SettingsLoaded = true;
		}
	})
	.fail(function(){status.textContent = states.unverified;})
	.always(function(){
		button.disabled = false;
		apply.disabled = !wg2SettingsLoaded;
	});
}

function applyWg2Settings(){
	var button = document.getElementById('wg2_apply');
	var result = document.getElementById('wg2_apply_result');
	var refresh = document.getElementById('wg2_status_refresh');
	var reload = false;
	if (button.disabled || !wg2SettingsLoaded)
		return;
	var enabled = wg2OptionEnabled('wg2_enable');
	if (enabled && !wg2ProfileReady) {
		result.textContent = '<#WG2SetupFirst#>';
		document.getElementById('wg2_port').focus();
		return;
	}
	var addressInput = document.getElementById('wg2_address');
	var address = wg2AddressCidr();
	var dns = document.getElementById('wg2_dns').value.trim();
	if (!validWg2ClientDns(dns)) {
		result.textContent = '<#WG2Invalid#>';
		document.getElementById('wg2_dns').focus();
		return;
	}
	if (enabled) {
		var parts = address.split(/[./]/);
		if (!/^\d{1,3}(?:\.\d{1,3}){3}\/\d{1,2}$/.test(address) ||
		    !parts.every(function(part){return String(Number(part)) === part && Number(part) <= 255;}) ||
		    Number(parts[0]) < 1 || Number(parts[0]) === 127 || Number(parts[0]) >= 224 ||
		    Number(parts[4]) < 1 || Number(parts[4]) > 32) {
			result.textContent = '<#WG2Invalid#>';
			addressInput.focus();
			return;
		}
	}
	button.disabled = refresh.disabled = true;
	result.textContent = '<#WG2Busy#>';
	$j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:45000,
		data:{action_mode:' ApplyWG2Server ',
			wg2_enable:enabled ? '1' : '0',
			wg2_address:address, wg2_port:document.getElementById('wg2_port').value.trim(), wg2_mtu:document.getElementById('wg2_mtu').value,
			wg2_endpoint:document.getElementById('wg2_endpoint').value.trim(), wg2_access:document.getElementById('wg2_access').value, wg2_client_dns:dns,
			wg2_router_dns:wg2OptionEnabled('wg2_router_dns') ? '1' : '0'}})
	.done(function(value){
		reload = value === 'applied' || value === 'restored' || value === 'restore_failed';
		result.textContent = value === 'applied' ? '<#WG2Applied#>' :
			value === 'restored' ? '<#WG2ApplyRestored#>' :
			value === 'restore_failed' ? '<#WG2RestoreFailed#>' :
			value === 'busy' ? '<#WG2Busy#>' :
			value === 'invalid' ? '<#WG2Invalid#>' : '<#WG2SaveFailed#>';
	})
	.fail(function(){result.textContent = '<#WG2SaveFailed#>';})
	.always(function(){
		button.disabled = refresh.disabled = false;
		if (reload) {
			wg2SettingsLoaded = false;
			refreshWg2Status();
		}
	});
}

function initWg2Profile(){
	var button = document.getElementById('wg2_init');
	var apply = document.getElementById('wg2_apply');
	var refresh = document.getElementById('wg2_status_refresh');
	var result = document.getElementById('wg2_apply_result');
	var port = document.getElementById('wg2_port').value;
	if (button.disabled || refresh.disabled || !wg2SettingsLoaded)
		return;
	if (!/^[1-9][0-9]{0,4}$/.test(port) || Number(port) > 65535) {
		result.textContent = '<#WG2Invalid#>';
		return;
	}
	button.disabled = apply.disabled = refresh.disabled = true;
	result.textContent = '<#WG2Busy#>';
	$j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:30000,
		data:{action_mode:' InitWG2Server ', wg2_port:port}})
	.done(function(value){
		result.textContent = value === 'created' ? '<#WG2Created#>' :
			value === 'save_failed' ? '<#WG2InitSaveFailed#>' : '<#WG2InitFailed#>';
	})
	.fail(function(){result.textContent = '<#WG2InitFailed#>';})
	.always(function(){
		button.disabled = apply.disabled = refresh.disabled = false;
		refreshWg2Status();
	});
}

function rotateWg2Key(){
    var button = document.getElementById('wg2_rotate_key');
    var output = document.getElementById('wg2_apply_result');
    if (button.disabled || !window.confirm('<#WG2RotateConfirm#>')) return;
    button.disabled = true;
    output.textContent = '<#WG2Busy#>';
    $j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:30000,
        data:{action_mode:' RotateWG2Key '}})
    .done(function(value){
        output.textContent = value === 'rotated' ? '<#WG2KeyRotated#>' :
            value === 'enabled' ? '<#WG2DisableFirst#>' : '<#WG2SaveFailed#>';
        if (value === 'rotated') {
            clearWg2Export();
            readWg2PublicKey();
        }
    })
    .fail(function(){output.textContent = '<#WG2SaveFailed#>';})
    .always(function(){button.disabled = false;});
}

function readWg2PublicKey(){
	var button = document.getElementById('wg2_copy_key');
	var output = document.getElementById('wg2_public_key');
	var status = document.getElementById('wg2_public_key_status');
	button.disabled = true;
	status.textContent = '';
	output.value = '';
	$j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:5000,
		data:{action_mode:' WG2ServerPublicKey '}})
	.done(function(value){
		if (/^[A-Za-z0-9+/]{43}=$/.test(value)) output.value = value;
		else status.textContent = '<#WG2Unverified#>';
	})
	.fail(function(){status.textContent = '<#WG2Unverified#>';})
	.always(function(){button.disabled = !output.value;});
}

function updateWg2Peer(remove){
	var button = document.getElementById('wg2_peer_add');
	var apply = document.getElementById('wg2_apply');
	var refresh = document.getElementById('wg2_status_refresh');
	var result = document.getElementById('wg2_peer_result');
	var address = document.getElementById('wg2_peer_address').value.trim().replace(/\/32$/, '');
	var original = document.getElementById('wg2_peer_original_key').value;
	var key = remove ? original : document.getElementById('wg2_peer_public_key').value.trim();
	var name = document.getElementById('wg2_peer_name').value.trim();
	if (button.disabled || refresh.disabled || !wg2SettingsLoaded)
		return;
	if ((!remove && !/^[A-Za-z0-9_. -]{0,32}$/.test(name)) ||
	    (!remove && !/^([0-9]{1,3}\.){3}[0-9]{1,3}$/.test(address)) ||
	    ((remove || original || key || !name) && !/^[A-Za-z0-9+/]{43}=$/.test(key))) {
		result.textContent = '<#WG2PeerRejected#>';
		return;
	}
	button.disabled = apply.disabled = refresh.disabled = true;
	result.textContent = '<#WG2Busy#>';
	$j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:30000,
		data:{action_mode:remove ? ' RemoveWG2Peer ' : original ? ' EditWG2Peer ' : ' AddWG2Peer ',
		    wg2_peer_address:address, wg2_peer_public_key:key, wg2_peer_original_key:original, wg2_peer_name:name}})
	.done(function(value){
		if (value === 'saved' || value === 'save_failed') {
			resetWg2PeerEditor();
            document.getElementById('wg2_peer_list').textContent = '';
            listWg2Peers();
		}
		result.textContent = value === 'saved' ? (remove ? '<#WG2PeerRemoved#>' : '<#WG2PeerSaved#>') :
			value === 'save_failed' ? (remove ? '<#WG2PeerRemoveSaveFailed#>' : '<#WG2PeerSaveFailed#>') : '<#WG2PeerRejected#>';
	})
	.fail(function(){result.textContent = '<#WG2SaveFailed#>';})
	.always(function(){button.disabled = apply.disabled = refresh.disabled = false;});
}

var wg2PeerListLoading = false;
function listWg2Peers(){
    var output = document.getElementById('wg2_peer_list');
    var rows = document.getElementById('wg2_saved_rows');
    if (wg2PeerListLoading) return;
    wg2PeerListLoading = true;
    rows.textContent = '';
    output.textContent = '<#WG2Busy#>';
    $j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:5000,
        data:{action_mode:' ListWG2PeerAccounts '}})
    .done(function(value){
        if (typeof value !== 'string' || value.indexOf('ok\n') !== 0) {
            output.textContent = '<#WG2Unverified#>';
            return;
        }
        value.slice(3).trim().split('\n').forEach(function(line){
            var peer = line.split('\t');
            if ((peer.length !== 2 && peer.length !== 3) || !/^\d{1,3}(?:\.\d{1,3}){3}\/32$/.test(peer[0]) ||
                !/^[A-Za-z0-9+/]{43}=$/.test(peer[1])) return;
            var row = rows.insertRow(-1);
            row.insertCell(-1).textContent = peer[2] || '—';
            var keyCell = row.insertCell(-1);
            keyCell.textContent = peer[1].slice(0, 10) + '…';
            keyCell.title = peer[1];
            row.insertCell(-1).textContent = peer[0];
            var choose = document.createElement('button');
            choose.type = 'button';
            choose.className = 'btn';
            choose.textContent = '<#WG2PeerEdit#>';
            choose.onclick = function(){
                selectWg2SavedPeer(peer);
                document.getElementById('wg2_peer_address').focus();
            };
            var actions = row.insertCell(-1);
            actions.appendChild(choose);
            [{label: 'QR', showQr: true}, {label: '.conf', showQr: false}].forEach(function(action){
                var button = document.createElement('button');
                button.type = 'button';
                button.className = 'btn';
                button.textContent = action.label;
                button.onclick = function(){
                    if (document.getElementById('wg2_peer_public_key').value !== peer[1]) {
                        selectWg2SavedPeer(peer);
                    }
                    var privateInput = document.getElementById('wg2_client_private');
                    if (privateInput.disabled) {
                        document.getElementById('wg2_export_status').textContent = '<#WG2ExportFailed#>';
                        return;
                    }
                    exportWg2Client(action.showQr);
                };
                actions.appendChild(document.createTextNode(' '));
                actions.appendChild(button);
            });
        });
        output.textContent = !rows.rows.length ? '<#Nodata#>' : '';
    })
    .fail(function(){output.textContent = '<#WG2Unverified#>';})
    .always(function(){wg2PeerListLoading = false;});
}

function selectWg2SavedPeer(peer){
    document.getElementById('wg2_peer_public_key').value = peer[1];
    document.getElementById('wg2_peer_original_key').value = peer[1];
    document.getElementById('wg2_peer_name').value = peer[2] || '';
    document.getElementById('wg2_peer_submit_label').textContent = '<#CTL_apply#>';
    document.getElementById('wg2_peer_remove').disabled = false;
    document.getElementById('wg2_peer_address').value = peer[0].slice(0, -3);
    document.getElementById('wg2_client_private').value = '';
    clearWg2Export();
}

var wg2ExportAvailable = false;


function resetWg2PeerEditor(){
    ['wg2_peer_address','wg2_peer_public_key','wg2_peer_original_key','wg2_peer_name',
        'wg2_client_private'].forEach(function(id){
        document.getElementById(id).value = '';
    });
    document.getElementById('wg2_peer_submit_label').textContent = '<#CTL_add#>';
    document.getElementById('wg2_peer_remove').disabled = true;
    clearWg2Export();
}

function enableWg2Export(){
	var output = document.getElementById('wg2_export_status');
	output.textContent = '<#WG2ExportFailed#>';
	if (window.location.protocol !== 'https:' || !window.crypto || !window.crypto.subtle)
		return;
	window.crypto.subtle.generateKey({name:'X25519'}, false, ['deriveBits'])
	.then(function(){
		wg2ExportAvailable = true;
		['wg2_client_private', 'wg2_export_download', 'wg2_export_show_qr'].forEach(function(id){
			document.getElementById(id).disabled = false;
		});
		output.textContent = '';
	})
	.catch(function(){});
}

function exportWg2Client(showQr){
	var privateInput = document.getElementById('wg2_client_private');
	var privateKey = privateInput.value.trim();
	var peer = document.getElementById('wg2_peer_public_key').value.trim();
	var host = document.getElementById('wg2_endpoint').value.trim();
	var fullTunnel = wg2OptionEnabled('wg2_full_tunnel');
	var dns = fullTunnel ? wg2SavedClientDns : '';
	var output = document.getElementById('wg2_export_status');
	var qr = document.getElementById('wg2_export_qr');
	var keyPattern = /^[A-Za-z0-9+/]{43}=$/;
	var attempt = ++wg2ExportGeneration;
	document.getElementById('wg2_export_hide').hidden = true;
	qr.textContent = '';
	privateInput.value = '';
	output.textContent = '<#WG2ExportFailed#>';
	if (wg2ExportAvailable && !privateKey && keyPattern.test(peer)) {
		output.textContent = '<#WG2Busy#>';
		$j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:5000,
			data:{action_mode:' WG2PeerExportKey ', wg2_peer_public_key:peer}})
		.done(function(key){
			if (attempt !== wg2ExportGeneration) return;
			if (!keyPattern.test(key)) {
				output.textContent = '<#WG2ExportFailed#>';
				privateInput.focus();
				return;
			}
			privateInput.value = key;
			exportWg2Client(showQr);
		})
		.fail(function(){
			if (attempt === wg2ExportGeneration) output.textContent = '<#WG2ExportFailed#>';
		});
		return;
	}
	if (!wg2ExportAvailable || !keyPattern.test(privateKey) ||
	    !keyPattern.test(peer) || !host || host.length > 253 ||
	    !validWg2ClientDns(dns) ||
	    !host.split('.').every(function(label){
		return /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$/.test(label);
	    }))
		return;
	var pkcs8 = new Uint8Array(48);
	pkcs8.set([48,46,2,1,0,48,5,6,3,43,101,110,4,34,4,32]);
	pkcs8.set(Uint8Array.from(atob(privateKey), function(c){return c.charCodeAt(0);}), 16);
	output.textContent = '<#WG2Busy#>';
	window.crypto.subtle.importKey('pkcs8', pkcs8, {name:'X25519'}, true, ['deriveBits'])
	.then(function(key){return window.crypto.subtle.exportKey('jwk', key);})
	.then(function(key){
		if (attempt !== wg2ExportGeneration)
			return;
		if (key.x !== peer.replace(/\+/g, '-').replace(/\//g, '_').slice(0, -1))
			throw new Error('peer mismatch');
		return $j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:5000,
			data:{action_mode:' WG2PeerExportInfo ', wg2_peer_public_key:peer}});
	})
	.then(function(reply){
		if (attempt !== wg2ExportGeneration)
			return;
		var fields = reply.trim().split('\t');
		if (fields.length !== 4 || !/^(?:[0-9]{1,3}\.){3}[0-9]{1,3}\/32$/.test(fields[0]) ||
		    !keyPattern.test(fields[1]) || !/^[1-9][0-9]{0,4}$/.test(fields[2]) || +fields[2] > 65535 ||
		    !/^(?:[0-9]{1,3}\.){3}[0-9]{1,3}\/32$/.test(fields[3]))
			throw new Error('invalid profile');
		var payload = '[Interface]\nPrivateKey = ' + privateKey + '\nAddress = ' + fields[0] +
			(fullTunnel && wg2SavedRouterDns ? '\nDNS = ' + fields[3].split('/')[0] : dns ? '\nDNS = ' + dns : '') +
			'\n\n[Peer]\nPublicKey = ' + fields[1] + '\nEndpoint = ' + host + ':' + fields[2] +
			'\nAllowedIPs = ' + (fullTunnel ? '0.0.0.0/0' : fields[3] +
				(/^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$/.test(lan_ipaddr_x) &&
				 lan_ipaddr_x + '/32' !== fields[3] ? ', ' + lan_ipaddr_x + '/32' : '')) + '\nPersistentKeepalive = 25\n';
		if (showQr) {
			new WRWifiQRCode(qr, {text:payload, width:256, height:256});
			qr.removeAttribute('title');
			document.getElementById('wg2_export_hide').hidden = false;
		} else {
			var url = URL.createObjectURL(new Blob([payload], {type:'text/plain;charset=utf-8'}));
			var link = document.createElement('a');
			link.href = url;
			link.download = 'wg2-client.conf';
			document.body.appendChild(link);
			link.click();
			link.remove();
			window.setTimeout(function(){URL.revokeObjectURL(url);}, 1000);
		}
		output.textContent = '<#WRVPNQRPrivate#>';
	})
	.catch(function(){
		if (attempt === wg2ExportGeneration) {
			qr.textContent = '';
			output.textContent = '<#WG2ExportFailed#>';
		}
	})
	.finally(function(){pkcs8.fill(0); privateKey = '';});
}

var wg2ExportGeneration = 0;
function clearWg2Export(){
	wg2ExportGeneration++;
	document.getElementById('wg2_export_hide').hidden = true;
	document.getElementById('wg2_export_qr').textContent = '';
	document.getElementById('wg2_export_status').textContent = '';
}
function hideWg2Export(){
	document.getElementById('wg2_client_private').value = '';
	clearWg2Export();
}
window.addEventListener('pagehide', hideWg2Export);

function initial(){
	if (typeof found_app_wg2_server === 'function' && found_app_wg2_server() && login_safe()) {
		document.getElementById('wg2_server_panel').style.display = '';
		refreshWg2Status();
		enableWg2Export();
	}
	show_banner(0);
	show_menu(3, -1, 0);
	show_footer();

	if (!found_app_ovpn())
		$j("#vpns_type option[value='2']").remove();
	else
	if (!support_ipv6() || ip6_service == ''){
		var o = document.form.vpns_ov_prot;
		for (var i = 0; i < 4; i++) {
			o.remove(2);
		}
	}

	if (!found_app_wg()) {
		$j("#vpns_type option[value='3']").remove();
	} else {
		if (found_app_awg())
			$j("#vpns_type option[value='3']").html('AmneziaWG');
	}

	if (openssl_util_found() && login_safe()) {
		if (!support_openssl_ec()) {
			var o = document.form.vpns_gen_rb;
			for (var i=0;i<5;i++) {
				o.remove(3);
			}
		}
		showhide_div('tbl_vpns_gen', 1);
	}

	change_vpns_enabled();

	var dedicatedWg2 = window.location.pathname === '/wireguard-server.asp';
	var wg2Visible = window.getComputedStyle(document.getElementById('wg2_server_panel')).display !== 'none';
	if (!dedicatedWg2) {
		var selectLegacyHash = function(){
			if (wg2Visible && /^#wg2_(settings|accounts|connected)$/.test(window.location.hash)) {
				clearTimeout(id_update_client_info);
				clientInfoGeneration++;
			} else {
				showTab(getHash());
			}
		};
		selectLegacyHash();
		window.addEventListener('hashchange', selectLegacyHash);
	}
	if (wg2Visible) {
		selectWg2Hash();
		window.addEventListener('hashchange', selectWg2Hash);
	}

	load_body();
}

function applyRule(){
	if(validForm()){
		showLoading();

		document.form.action_mode.value = " Restart ";
		document.form.current_page.value = "/vpnsrv.asp";
		document.form.next_page.value = "";

		document.form.submit();
	}
}

function valid_vpn_subnet(o){
	var ip4v = parse_ipv4_addr(o.value);
	if (ip4v == null){
		alert(o.value + " <#JS_validip#>");
		o.focus();
		o.select();
		return false;
	}

	if (!(ip4v[0] == 192 && ip4v[1] == 168) && !(ip4v[0] == 172 && (ip4v[1] & 240) == 16) && !(ip4v[0] == 10)){
		alert("Please set VPN subnet to 10.x.x.x, 172.[16-31].x.x or 192.168.x.x !");
		o.focus();
		o.select();
		return false;
	}

	var ip4l = parse_ipv4_addr(lan_ipaddr_x);
	if (ip4l != null){
		if ((ip4v[0] == ip4l[0]) && (ip4v[1] == ip4l[1]) && (ip4v[2] == ip4l[2])){
			alert("Please set VPN subnet not equal LAN subnet (" + ip4l[0] + '.' + ip4l[1] + '.' + ip4l[2] + ".x)!");
			o.focus();
			o.select();
			return false;
		}
	}

	ip4v[3] = 0;

	o.value = ip4v[0] + '.' + ip4v[1] + '.' + ip4v[2] + '.' + ip4v[3];

	return true;
}

function valid_rlan_subnet(oa, om){
	var ip4ra = parse_ipv4_addr(oa.value);
	var ip4rm = parse_ipv4_addr(om.value);
	if (ip4ra == null){
		alert(oa.value + " <#JS_validip#>");
		oa.focus();
		oa.select();
		return false;
	}
	if (ip4rm == null || isMask(om.value) <= 0){
		alert(om.value + " <#JS_validmask#>");
		om.focus();
		om.select();
		return false;
	}

	for (i=0;i<4;i++)
		ip4ra[i] = ip4ra[i] & ip4rm[i];
	var r_str = ip4ra[0] + '.' + ip4ra[1] + '.' + ip4ra[2] + '.' + ip4ra[3];

	if (matchSubnet2(oa.value, om.value, lan_ipaddr_x, lan_netmask_x)) {
		alert("Please set remote subnet not equal LAN subnet (" + r_str + ")!");
		oa.focus();
		oa.select();
		return false;
	}

	oa.value = r_str;

	return true;
}

function validForm(){
	if (!document.form.vpns_enable[0].checked)
		return true;

	var mode = document.form.vpns_type.value;
	if (mode == "3") {
		if(!validate_range(document.form.vpns_wg_port, 1, 65535))
			return false;
		if(!validate_range(document.form.vpns_wg_mtu, 1000, 1420))
			return false;
		if(!valid_vpn_subnet(document.form.vpns_vnet))
			return false;
	} else if (mode == "2") {
		if(!validate_range(document.form.vpns_ov_port, 1, 65535))
			return false;

		if (document.form.vpns_ov_mode.value == "1")
			return valid_vpn_subnet(document.form.vpns_vnet);
	}
	else {
		if(!validate_range(document.form.vpns_mtu, 1000, 1460))
			return false;
		if(!validate_range(document.form.vpns_mru, 1000, 1460))
			return false;

		if (document.form.vpns_vuse.value != "0")
			return valid_vpn_subnet(document.form.vpns_vnet);
	}

	var o_cli0 = document.form.vpns_cli0;
	var o_cli1 = document.form.vpns_cli1;

	var vpns_cli0_ip = parseInt(o_cli0.value);
	var vpns_cli1_ip = parseInt(o_cli1.value);

	var snet_min = get_subnet_num(lan_ipaddr_x, lan_netmask_x, 0);
	var snet_max = get_subnet_num(lan_ipaddr_x, lan_netmask_x, 1);
	var snet_pool = (snet_max-snet_min) - 1;
	if (snet_pool > 254)
		snet_pool = 254;

	if(vpns_cli0_ip < 1 || vpns_cli0_ip >= snet_pool){
		alert("Start IP value should be between 1 and "+(snet_pool-1)+"!");
		o_cli0.focus();
		o_cli0.select();
		return false;
	}

	if(vpns_cli1_ip < 2 || vpns_cli1_ip > snet_pool){
		alert("End IP value should be between 2 and "+snet_pool+"!");
		o_cli1.focus();
		o_cli1.select();
		return false;
	}

	if(vpns_cli0_ip >= vpns_cli1_ip){
		alert("End IP value should higher than Start IP!");
		o_cli1.focus();
		o_cli1.select();
		return false;
	}

	if((vpns_cli1_ip - vpns_cli0_ip) > 50){
		alert("VPN server allow max 50 clients!");
		o_cli1.focus();
		o_cli1.select();
		return false;
	}

	return true;
}

function done_validating(action){
	if (action == " Add " || action == " Del ")
		refreshpage();
}

function textarea_ovpn_enabled(v){
	inputCtrl(document.form['ovpnsvr.server.conf'], v);
	if (!login_safe())
		v=0;
	inputCtrl(document.form['ovpnsvr.ca.crt'], v);
	inputCtrl(document.form['ovpnsvr.dh1024.pem'], v);
	inputCtrl(document.form['ovpnsvr.server.crt'], v);
	inputCtrl(document.form['ovpnsvr.server.key'], v);
	inputCtrl(document.form['ovpnsvr.ta.key'], v);
	inputCtrl(document.form['ovpnsvr.stc2.key'], v);
}

function change_vpns_enabled(){
	var v = document.form.vpns_enable[0].checked;

	showhide_div('tab_vpns_cli', v);
	showhide_div('tbl_vpn_config', v);
	showhide_div('tbl_vpn_pool', v);

	if (!v){
		showhide_div('tab_vpns_ssl', 0);
		showhide_div('tab_vpns_acl', 0);
		textarea_ovpn_enabled(0);
	} else {
		change_vpns_type();
	}
}

function change_vpns_type(){
	var mode = document.form.vpns_type.value;
	var is_ov = (mode == "2") ? 1 : 0;
	var is_wg = (mode == "3") ? 1 : 0;

	var o = document.form.vpns_vuse;
	free_options(o);
	if (!is_ov)
		add_option(o, "<#VPNS_VUse_Item0#>", "0", (vpn_ipvuse_x == '0') ? 1 : 0);
	add_option(o, "<#VPNS_VUse_Item1#>", "1", (vpn_ipvuse_x == '1') ? 1 : 0);
	add_option(o, "<#VPNS_VUse_Item2#>", "2", (vpn_ipvuse_x == '2') ? 1 : 0);

	showhide_div('tab_vpns_ssl', is_ov);

	showhide_div('row_vpns_auth', !is_ov && !is_wg);
	showhide_div('row_vpns_mppe', !is_ov && !is_wg);
	showhide_div('row_vpns_mtu', !is_ov && !is_wg);
	showhide_div('row_vpns_mru', !is_ov && !is_wg);
	showhide_div('row_vpns_script', !is_wg);

	showhide_div('row_vpns_ov_mode', is_ov);
	showhide_div('row_vpns_ov_prot', is_ov);
	showhide_div('row_vpns_ov_port', is_ov);
	showhide_div('row_vpns_ov_mdig', is_ov);
	showhide_div('row_vpns_ov_ciph', is_ov);
	showhide_div('row_vpns_ov_ncp_clist', is_ov);
	showhide_div('row_vpns_ov_compress', is_ov);
	showhide_div('row_vpns_ov_atls', is_ov);
	showhide_div('row_vpns_ov_tcv2', is_ov);
	showhide_div('row_vpns_ov_rdgw', is_ov);
	showhide_div('row_vpns_ov_conf', is_ov);

	showhide_div('certs_hint', is_ov && !openvpn_srv_cert_found());

	textarea_ovpn_enabled(is_ov);

	showhide_div('row_vpns_wg_port', is_wg);
	showhide_div('row_vpns_wg_private', is_wg);
	showhide_div('row_vpns_wg_public', is_wg);
	showhide_div('row_vpns_wg_ext_addr', is_wg);
	showhide_div('row_vpns_wg_mtu', is_wg);

	document.form.vpns_pass_x_0.value = "";
	document.form.vpns_user_x_0.value = "";
	document.form.vpns_addr_x_0.value = "";
	document.form.vpns_rnet_x_0.value = "";
	document.form.vpns_rmsk_x_0.value = "";
	showhide_div('button_client_genkey', is_wg)
	$('td_client_genkey').setAttribute('class', '');
	$("wnd_vpns_cli_stat").innerHTML = "<#RouterConfig_GWStaticIF_itemname#>";

	if (is_wg){
		$('td_client_genkey').setAttribute('class', 'input-append');
		$("col_pass").innerHTML = "<#WG_Private_key#>:";
		$("div_acl_info").innerHTML = "<#VPNS_Accnt_Info5#>";
		$("wnd_vpns_cli_stat").innerHTML = "<#VPNS_LatestHandshake#>";
		inputCtrl(document.form.vpns_pass_x_0, 1);
	} else if (is_ov){
		showhide_div('row_vpns_cast', 0);

		$("col_pass").innerHTML = "";
		$("div_acl_info").innerHTML = "<#VPNS_Accnt_Info2#></br><#VPNS_Accnt_Info3#>";
		inputCtrl(document.form.vpns_pass_x_0, 0);

		if (openssl_util_found() && login_safe() && openvpn_srv_cert_found()) {
			if (!support_openssl_ec()) {
				var o = document.form.vpns_exp_rb;
				for (var i=0;i<5;i++) o.remove(3);
			}
			showhide_div('row_vpns_exp', 1);
		}

		change_vpns_ov_atls();
		change_vpns_ov_tcv2();
	}else{
		showhide_div('tab_vpns_acl', 1);

		$("col_pass").innerHTML = "<#ISP_Authentication_pass#>";
		$("div_acl_info").innerHTML = "<#VPNS_Accnt_Info1#></br><#VPNS_Accnt_Info4#>";
		inputCtrl(document.form.vpns_pass_x_0, 1);

		showhide_div('row_vpns_vuse', 1);
		showhide_div('row_vpns_actl', (fw_enable_x == "1"));
	}

	change_vpns_vnet_enable();
}

function calc_vpn_addr(vnet_show,is_openvpn){
	var lastdot;
	var lan_part = lan_ipaddr_x;
	var vpn_part = vpn_ipvnet_x;
	var vpn_last = (is_openvpn == 1) ? '254' : '51';

	lastdot = lan_part.lastIndexOf(".");
	if (lastdot > 3)
		lan_part = lan_part.slice(0, lastdot+1);

	lastdot = vpn_part.lastIndexOf(".");
	if (lastdot > 3)
		vpn_part = vpn_part.slice(0, lastdot+1);

	$("lanip1").innerHTML = lan_part;
	$("lanip2").innerHTML = lan_part;

	$("vpnip1").innerHTML = vpn_part + '2';
	$("vpnip2").innerHTML = vpn_part + vpn_last;

	if (vnet_show){
		$("vpnip0").innerHTML = vpn_part + '1';
		$("vpnip3").innerHTML = vpn_part;
	}else{
		$("vpnip0").innerHTML = lan_part + document.form.vpns_cli0.value;
		$("vpnip3").innerHTML = lan_part;
	}
}

function show_pool_controls(vnet_show,is_openvpn){
	var dhcp_show = 0;

	calc_vpn_addr(vnet_show, is_openvpn);

	showhide_div('row_vpns_vnet', vnet_show);
	showhide_div('row_pool_view', vnet_show);
	showhide_div('row_pool_edit', !vnet_show);

	if (!vnet_show) {
		if (dhcp_enable_x == "1")
			dhcp_show = 1;
	}

	showhide_div('row_lan_dhcp', dhcp_show);
}

function change_vpns_vnet_enable(){
	var vnet_show;
	var rnet_show;
	var is_openvpn = (document.form.vpns_type.value == "2") ? 1 : 0;
	var is_wg = (document.form.vpns_type.value == "3") ? 1 : 0;

	if (is_wg){
		vnet_show = 1;
		rnet_show = vnet_show;
		showhide_div('tab_vpns_acl', vnet_show);
		showhide_div('row_vpns_vuse', 0);
		showhide_div('row_vpns_cast', 0);
		showhide_div('row_vpns_actl', (vnet_show && fw_enable_x == "1"));
	}else
	if (is_openvpn){
		vnet_show = (document.form.vpns_ov_mode.value == "1") ? 1 : 0;
		rnet_show = vnet_show;
		showhide_div('tab_vpns_acl', vnet_show);
		showhide_div('row_vpns_vuse', vnet_show);
		showhide_div('row_vpns_actl', (vnet_show && fw_enable_x == "1"));
	}else{
		vnet_show = (document.form.vpns_vuse.value != "0") ? 1 : 0;
		rnet_show = 1;
		showhide_div('row_vpns_cast', !vnet_show);
	}

	if (!rnet_show){
		document.form.vpns_rnet_x_0.value = "";
		document.form.vpns_rmsk_x_0.value = "";
	}

	inputCtrl(document.form.vpns_rnet_x_0, rnet_show);
	inputCtrl(document.form.vpns_rmsk_x_0, rnet_show);

	show_pool_controls(vnet_show, is_openvpn || is_wg);
	showACLList(vnet_show, rnet_show, is_openvpn, is_wg);
}

function change_vpns_ov_atls() {
	var v = (document.form.vpns_ov_atls.value != "0") ? 1 : 0;

	showhide_div('row_ta_key', v);
	if (!login_safe())
		v=0;
	inputCtrl(document.form['ovpnsvr.ta.key'], v);

}

function change_vpns_ov_tcv2() {
	var v = (document.form.vpns_ov_tcv2.value == "1") ? 1 : 0;

	showhide_div('row_stc2_key', v);
	if (!login_safe())
		v=0;
	inputCtrl(document.form['ovpnsvr.stc2.key'], v);
}

function isValidString_letters_numbers(str) {
	return /^[a-zA-Z0-9-_.]+$/.test(str);
}

function markGroupACL(o, c, b) {
	var acl_addr;
	document.form.group_id.value = "VPNSACLList";
	if(b == " Add "){
		if (document.form.vpns_num_x_0.value >= c){
			alert("<#JS_itemlimit1#> " + c + " <#JS_itemlimit2#>");
			return false;
		}

		if (document.form.vpns_user_x_0.value==""){
			alert("<#JS_fieldblank#>");
			document.form.vpns_user_x_0.focus();
			document.form.vpns_user_x_0.select();
			return false;
		}

		if (!isValidString_letters_numbers(document.form.vpns_user_x_0.value)){
			alert("<#JS_field_noletter#>");
			document.form.vpns_user_x_0.focus();
			document.form.vpns_user_x_0.select();
			return false;
		}

		if ( (document.form.vpns_type.value == "2" || document.form.vpns_type.value == "3") && document.form.vpns_addr_x_0.value == "") {
			alert("<#JS_fieldblank#>");
			document.form.vpns_addr_x_0.focus();
			document.form.vpns_addr_x_0.select();
			return false;
		}

		if ( document.form.vpns_type.value == "3" && document.form.vpns_pass_x_0.value == "") {
			alert("<#JS_fieldblank#>");
			document.form.vpns_pass_x_0.focus();
			document.form.vpns_pass_x_0.select();
			return false;
		}

		var addrField = document.form.vpns_addr_x_0;
		acl_addr = addrField.value.trim();
		if (acl_addr && !/^[0-9]{1,3}$/.test(acl_addr)) {
			alert("<#JS_validip#>");
			addrField.focus();
			addrField.select();
			return false;
		}
		if (acl_addr) {
			acl_addr = Number(acl_addr);
			if (acl_addr < 2 || acl_addr > 254) {
				alert("<#JS_validip#> (2–254)");
				addrField.focus();
				addrField.select();
				return false;
			}
			addrField.value = String(acl_addr);
		}

		if (document.form.vpns_rnet_x_0.value.length > 0 || document.form.vpns_rmsk_x_0.value.length > 0) {
			if (!valid_rlan_subnet(document.form.vpns_rnet_x_0, document.form.vpns_rmsk_x_0))
				return false;
		}

		for(i=0; i< ACLList.length; i++){
			if(document.form.vpns_user_x_0.value==ACLList[i][0]) {
				alert('<#JS_duplicate#>' + ' (' + ACLList[i][0] + ')' );
				document.form.vpns_user_x_0.focus();
				document.form.vpns_user_x_0.select();
				return false;
			}
			if((document.form.vpns_addr_x_0.value!="") &&
			   (document.form.vpns_addr_x_0.value==ACLList[i][2])) {
				alert('<#JS_duplicate#>' + ' (' + ACLList[i][0] + ')' );
				document.form.vpns_addr_x_0.focus();
				document.form.vpns_addr_x_0.select();
				return false;
			}
		}
	}
	pageChanged = 0;
	document.form.current_page.value = "/vpnsrv.asp#acl";
	document.form.action_mode.value = b;
	return true;
}

var id_timeout_btn_gen;
function flashing_btn_gen(btn_id,is_shown){
	var $btn=$j(btn_id);
	if (is_shown)
		$btn.val('Please wait...');
	else
		$btn.val('');
	id_timeout_btn_gen = setTimeout("flashing_btn_gen('"+btn_id+"',"+!is_shown+")", 250);
}

function reset_btn_gen(is_refresh){
	var $btn=$j('#vpns_gen_bn');
	$btn.removeClass('alert-error').removeClass('alert-success');
	$btn.val('<#VPNS_GenNew#>');
	if (is_refresh)
		location.href = "vpnsrv.asp";
}

function reset_btn_exp(){
	var $btn=$j('#vpns_exp_bn');
	$btn.removeClass('alert-error').removeClass('alert-success');
	$btn.val('<#VPNS_Export#>');
}

function wg_pubkey(key){
	if (!login_safe())
		return false;

	if (document.form.vpns_wg_private.value.length !== 44) {
		document.form.vpns_wg_public.value = "";
		return;
	}

	$j.post('/apply.cgi',
	{
		'action_mode': ' wg_action ',
		'action': 'pubkey',
		'privkey': document.form.vpns_wg_private.value
	},
	function(response){
		document.form.vpns_wg_public.value = response;
	});
}

function wg_genkey(){
	if (!login_safe())
		return false;
	$j.post('/apply.cgi',
	{
		'action_mode': ' wg_action ',
		'action': 'genkey'
	},
	function(response){
		document.form.vpns_wg_private.value = response;

		$j.post('/apply.cgi',
		{
			'action_mode': ' wg_action ',
			'action': 'pubkey',
			'privkey': document.form.vpns_wg_private.value
		},
		function(response){
			document.form.vpns_wg_public.value = response;
		});
	});
	document.form.vpns_wg_private.focus();
}

function wg_client_genkey(){
	if (!login_safe())
		return false;
	$j.post('/apply.cgi',
	{
		'action_mode': ' wg_action ',
		'action': 'genkey'
	},
	function(response){
		document.form.vpns_pass_x_0.value = response;
	});
}

function create_server_cert(){
	if(!confirm('<#VPNS_Query#>'))
		return false;
	var $btn=$j('#vpns_gen_bn');
	flashing_btn_gen('#vpns_gen_bn',1);
	$btn.addClass('alert-error');
	$j.ajax({
		type: "post",
		url: "/apply.cgi",
		data: {
			action_mode: " CreateCertOVPNS ",
			common_name: $('vpns_gen_cn').value,
			rsa_bits: $('vpns_gen_rb').value,
			days_valid: $('vpns_gen_dv').value
		},
		dataType: "json",
		error: function(xhr) {
			clearTimeout(id_timeout_btn_gen);
			$btn.val('Failed!');
			setTimeout("reset_btn_gen(0)", 1500);
		},
		success: function(response) {
			var sys_result = (response != null && typeof response === 'object' && "sys_result" in response)
				? response.sys_result : -1;
			clearTimeout(id_timeout_btn_gen);
			if(sys_result == 0){
				$btn.removeClass('alert-error').addClass('alert-success');
				$btn.val('Success!');
				setTimeout("reset_btn_gen(1)", 1000);
			}else{
				$btn.val('Failed!');
				setTimeout("reset_btn_gen(0)", 1500);
			}
		}
	});
}

function export_client_ovpn(cn){
	if (cn == '')
		cn = $('vpns_exp_cn').value;
	var $btn=$j('#vpns_exp_bn');
	flashing_btn_gen('#vpns_exp_bn',1);
	$btn.addClass('alert-error');
	$j.ajax({
		type: "post",
		url: "/apply.cgi",
		data: {
			action_mode: " ExportConfOVPNC ",
			common_name: cn,
			rsa_bits: $('vpns_exp_rb').value,
			days_valid: $('vpns_exp_dv').value
		},
		dataType: "json",
		error: function(xhr) {
			clearTimeout(id_timeout_btn_gen);
			$btn.val('Failed!');
			setTimeout("reset_btn_exp()", 1500);
		},
		success: function(response) {
			var sys_result = (response != null && typeof response === 'object' && "sys_result" in response)
				? response.sys_result : -1;
			clearTimeout(id_timeout_btn_gen);
			if(sys_result == 0){
				$btn.removeClass('alert-error');
				$btn.val('<#VPNS_Export#>');
				location.href = 'client.ovpn';
			}else{
				$btn.val('Failed!');
				setTimeout("reset_btn_exp()", 1500);
			}
		}
	});
}

function export_client_wg(num){
	if (window.location.protocol !== 'https:') {
		alert('<#WG2ExportFailed#>');
		return false;
	}
	const blob = new Blob([$('wg_client_config' + num).innerHTML], { type: 'application/octet-stream' });
	const url = URL.createObjectURL(blob);

	const a = document.createElement('a');
	a.href = url;
	a.download = ACLList[num][0] + '_wg.conf';

	document.body.appendChild(a);
	a.click();

	document.body.removeChild(a);
	URL.revokeObjectURL(url);
}

function export_client_wg_qr(num){
	if (window.location.protocol !== 'https:') {
		alert('<#WG2ExportFailed#>');
		return false;
	}
	if (!login_safe())
		return false;
	if (!ACLList[num][0]) return

	var chevron_down = ' <i style="scale: 75%" class="icon-chevron-down"/>';
	var chevron_up = ' <i style="scale: 75%" class="icon-chevron-up"/>';

	for(var i = 0; i < ACLList.length; i++){
		if (i == num) continue;
		$('showqr' + i).innerHTML = chevron_down;
		showhide_div('ACLList_Block_qr' + i, 0);
	}

	spoiler_toggle('ACLList_Block_qr' + num);

	if ($("ACLList_Block_qr" + num).style.display == "none")
		$('showqr' + num).innerHTML = chevron_down;
	else
		$('showqr' + num).innerHTML = chevron_up;

	if ($('wg_client' + num).innerHTML) return;

	$j.post('/apply.cgi',
	{
		'action_mode': ' ExportWGConf ',
		'common_name': ACLList[num][0]
	},
	function(response){
		if (response) {
			new QRCode(document.getElementById("wg_client" + num), {text: response, width: 256, height: 256});
			$('wg_client_config' + num).innerHTML = response;
			$('wg_client_file' + num).innerHTML = ACLList[num][0] + '_wg.conf';
			showhide_div("wg_row_conf" + num, 1);
		}
	});
}

function showACLList(vnet_show,rnet_show,is_openvpn, is_wg){
	var code;
	var acl_pass;
	var acl_addr;
	var acl_rnet;
	var addr_part = lan_ipaddr_x;
	if (vnet_show)
		addr_part = vpn_ipvnet_x;
	var lastdot = addr_part.lastIndexOf(".");
	if (lastdot > 3)
		addr_part = addr_part.slice(0, lastdot+1);

	code = '<table width="100%" cellspacing="0" cellpadding="3" class="table table-list">';
	if(ACLList.length == 0)
		code +='<tr><td colspan="5" style="text-align: center; padding-bottom: 0px;"><div class="alert alert-info"><#IPConnection_VSList_Norule#></div></td></tr>';
	else{
		for(var i = 0; i < ACLList.length; i++){
			acl_pass = '';
			acl_rnet = '';
			if (rnet_show) {
				if (ACLList[i][3] != "" && ACLList[i][4] != "")
					acl_rnet = ACLList[i][3] + ' / ' + ACLList[i][4];
			}

			if (is_wg){
				acl_pass += '<a href="javascript:export_client_wg_qr(\'' + i + '\');"><#VPNS_Export_WG#><span id="showqr'+ i +'"> <i style="scale: 75%" class="icon-chevron-down"/></span></a>';
			} else
			if (is_openvpn){
				if (openssl_util_found() && openvpn_srv_cert_found() && login_safe())
					acl_pass = '<a href="javascript:export_client_ovpn(\'' + ACLList[i][0] + '\');"><#VPNS_Export#></a>';
			}else
				acl_pass = '*****';

			if (ACLList[i][2] == "")
				acl_addr = '*';
			else
				acl_addr = addr_part + ACLList[i][2];

			code += '<tr id="row' + i + '">';
			code += '<td width="19%">&nbsp;' + ACLList[i][0] + '</td>';
			code += '<td width="25%">&nbsp;' + acl_pass + '</td>';
			code += '<td width="17%">&nbsp;' + acl_addr + '</td>';
			code += '<td width="34%">&nbsp;' + acl_rnet + '</td>';
			code += '<td width="5%" style="text-align: center;"><input type="checkbox" name="VPNSACLList_s" value="' + i + '" onClick="changeBgColor(this,' + i + ');" id="check' + i + '"></td>';
			code += '</tr>';
			if (is_wg){
				code += '<tr id="ACLList_Block_qr' + i + '" style="display: none;">';
				code += '<td id="wg_row_conf' + i + '" colspan="4" style="padding-top: 0px; padding-bottom: 0px; border: 0 none; display: none;">';

				code += '<table width="100%" cellspacing="0" cellpadding="3" style="margin-bottom: 8px;">';
				code += '<tr><td width="256px" style="border: 0 none; vertical-align: top;">';
				code += '<div id="wg_client' + i + '"></div>';
				code += '</td>';
				code += '<td style="border: 0 none; vertical-align: top; padding-right: 0px;">';
				code += '<input id="wg_client_save' + i + '" type="button" onclick="export_client_wg(' + i + ');" value="<#CTL_onlysave#>" class="btn btn-success" style="width: 160px;">';
				code += '<span style="padding-left: 8px;" id="wg_client_file' + i + '"></span>'
				code += '<pre style="margin-top: 8px; line-height: 1.2em; font-size: 12px;" id="wg_client_config' + i + '"></pre>';
				code += '</td></tr>';
				code += '</table>';

				code += '</td>';
				code += '<td style="display: none; border: 0 none">';
				code += '</td>';
				code += '</tr>';
			}
		}
		code += '<tr>';
		code += '<td colspan="4" style="padding-bottom: 0px;">&nbsp;</td>'
		code += '<td style="padding-bottom: 0px;"><button class="btn btn-danger" type="submit" onclick="markGroupACL(this, 50, \' Del \');" name="VPNSACLList"><i class="icon icon-minus icon-white"></i></button></td>';
		code += '</tr>'
	}
	code += '</table>';

	$("ACLList_Block").innerHTML = code;
}

function changeBgColor(obj, num){
	$("row" + num).style.background=(obj.checked)?'#D9EDF7':'whiteSmoke';
}

function bytesToIEC(bytes, precision){
        var absval = Math.abs(bytes);
        var kilobyte = 1024;
        var megabyte = kilobyte * 1024;
        var gigabyte = megabyte * 1024;
        var terabyte = gigabyte * 1024;
        var petabyte = terabyte * 1024;

        if(absval < kilobyte)
                return bytes;
        else if(absval < megabyte)
                return (bytes / kilobyte).toFixed(precision) + 'K';
        else if(absval < gigabyte)
                return (bytes / megabyte).toFixed(precision) + 'M';
        else if(absval < terabyte)
                return (bytes / gigabyte).toFixed(precision) + 'G';
        else if(absval < petabyte)
                return (bytes / terabyte).toFixed(precision) + 'T';
        else
                return (bytes / petabyte).toFixed(precision) + 'P';
}

function createBodyTable(){
	var t_body = '';
	var traffic;
	var username, down, up;
	var options = {
		month: 'long',
		day: 'numeric',
		hour: 'numeric',
		minute: 'numeric'
	};
	var is_wg = (document.form.vpns_type.value == "3") ? 1 : 0;
	if(vpn_clients.length > 0){
		try{
			$j.each(vpn_clients, function(i, client){
				var date = new Date(client[3] * 1000);
				t_body += '<tr class="client">\n';
				t_body += '  <td>'+ client[0].split("/")[0] +'</td>\n';
				t_body += '  <td>'+ client[1].split(":")[0] +'</td>\n';
				if (is_wg) {
					traffic = client[2].split(/\s+/);
					t_body += '  <td>'+traffic[0]+'&nbsp;&nbsp;<i class="icon-arrow-down"/>' + bytesToIEC(traffic[1], 1) + '&nbsp;<i class="icon-arrow-up"/>' + bytesToIEC(traffic[2], 1) +'</td>\n';
					t_body += '  <td>'+date.toLocaleString($j("preferred_lang").value, options)+'</td>\n';

				} else {
					t_body += '  <td>'+client[2]+'</td>\n';
					t_body += '  <td>'+client[3]+'</td>\n';
				}
				t_body += '</tr>\n';
			});
		}
		catch(err){}
	}else{
		t_body += '<tr class="client">\n';
		t_body += '  <td colspan="4" style="text-align: center;"><div class="alert alert-info"><#Nodata#></div></td>\n';
		t_body += '</tr>\n';
	}
	$j('#wnd_vpns_cli table tr.client').remove();
	$j('#wnd_vpns_cli table:first').append(t_body);
}

var id_update_client_info = 0;
var clientInfoGeneration = 0;
function update_client_info(generation){
	if (generation !== clientInfoGeneration)
		return;
	$j.get('/vpn_clients.asp', function(response){
		if (generation !== clientInfoGeneration)
			return;
		vpn_clients = eval(response);
		createBodyTable();
		id_update_client_info = setTimeout(function(){update_client_info(generation);}, 3000);
	});
}

var arrHashes = ["cfg", "ssl", "acl", "cli"];
function showTab(curHash){
	var obj = $('tab_vpns_'+curHash.slice(1));
	if (obj == null || obj.style.display == 'none')
		curHash = '#cfg';
	clearTimeout(id_update_client_info);
	var generation = ++clientInfoGeneration;
	if (curHash === '#cli')
		update_client_info(generation);

	for(var i = 0; i < arrHashes.length; i++){
		if(curHash == ('#'+arrHashes[i])){
			$j('#tab_vpns_'+arrHashes[i]).parents('li').addClass('active');
			$j('#tab_vpns_'+arrHashes[i]).attr('aria-current', 'true');
			$j('#wnd_vpns_'+arrHashes[i]).show();
		}else{
			$j('#wnd_vpns_'+arrHashes[i]).hide();
			$j('#tab_vpns_'+arrHashes[i]).parents('li').removeClass('active');
			$j('#tab_vpns_'+arrHashes[i]).removeAttr('aria-current');
		}
	}
}

function getHash(){
	var curHash = window.location.hash.toLowerCase();
	for(var i = 0; i < arrHashes.length; i++){
		if(curHash == ('#'+arrHashes[i]))
			return curHash;
	}
	return ('#'+arrHashes[0]);
}
</script>
<style>
.caption-bold {
    font-weight: bold;
}
.table-list td {
    padding: 6px 8px;
}
.table-list input,
.table-list select {
    margin-top: 0px;
    margin-bottom: 0px;
}
</style>
<style>
.wg2-toggle { min-width:58px; border:1px solid #888; border-radius:14px; background:#767676; color:white; font-weight:bold; padding:2px 9px; }
.wg2-toggle[aria-checked="true"] { background:#287c46; border-color:#246b3d; }
.wg2-toggle[aria-checked="true"] .wg2-off, .wg2-toggle[aria-checked="false"] .wg2-on { display:none; }
.wg2-toggle:disabled { opacity:.55; }
.wg2-toggle.wg2-classic-switch {
    width:59px; min-width:59px; height:27px; padding:0; border:0;
    border-radius:0; vertical-align:middle;
    background:transparent url(/bootstrap/img/itoggle.png) 100% -27px no-repeat;
}
.wg2-toggle.wg2-classic-switch[aria-checked="true"] { background-position:0 -27px; }
.wg2-toggle.wg2-classic-switch[aria-checked="true"]:not(:disabled) {
    -webkit-filter:hue-rotate(-75deg) saturate(1.15);
    filter:hue-rotate(-75deg) saturate(1.15);
}
.wg2-classic-switch span { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0,0,0,0); }

#wg2_server_panel [hidden],
#wr_vpn_qr_hide[hidden],
#wg2_export_qr:empty { display:none!important; }
#wg2_apply { width:219px; max-width:100%; margin:0; }
#wg2_settings .vpn-settings-actions { text-align:center; padding:16px 8px; }
#wg2_apply_result:not(:empty) { display:block; margin-top:6px; }
/* The settings tables use the same Classic grid for both server protocols. */
.vpn-server-settings { width:100%; table-layout:fixed; }
.vpn-server-settings > colgroup > col { width:50%; }
#wg2_server_panel .table input:not([type="hidden"]),
#wg2_server_panel .table select {
    box-sizing:border-box;
    width:200px;
    max-width:100%;
    height:26px;
    margin-bottom:0;
}
#wg2_settings label { display:inline; margin:0; }
#wg2_accounts .wg2-peer-table { width:100%; table-layout:fixed; }
#wg2_accounts .wg2-peer-table > colgroup > col:nth-child(1) { width:18%; }
#wg2_accounts .wg2-peer-table > colgroup > col:nth-child(2) { width:32%; }
#wg2_accounts .wg2-peer-table > colgroup > col:nth-child(3) { width:20%; }
#wg2_accounts .wg2-peer-table > colgroup > col:nth-child(4) { width:30%; }
#wg2_accounts .wg2-peer-table input:not([type="hidden"]) { width:100%; min-width:0; }
#wg2_accounts .wg2-peer-table .wg2-peer-actions { white-space:normal; }
#wg2_accounts .wg2-peer-table .wg2-peer-actions .btn { margin:2px 2px 2px 0; }
#wg2_accounts .wg2-peer-table .help-block { margin:4px 0 0; font-size:11px; }
#wg2_accounts .wg2-peer-list-status:not(:empty) { display:block; margin:4px 0 8px; }
#wg2_settings .wg2-key-controls { display:flex; flex-wrap:wrap; align-items:center; gap:4px; }
#wg2_settings .vpn-field-hint { color:#888; white-space:nowrap; }
</style>
</head>

<body onload="initial();" onunload="unload_body();">
<script>
    if(get_ap_mode()){
        alert("<#page_not_support_mode_hint#>");
        location.href = "/as.asp";
    }
</script>

<div class="wrapper">
    <div class="container-fluid" style="padding-right: 0px">
        <div class="row-fluid">
            <div class="span3"><center><div id="logo"></div></center></div>
            <div class="span9" >
                <div id="TopBanner"></div>
            </div>
        </div>
    </div>

    <br>

    <div id="Loading" class="popup_bg"></div>

    <iframe name="hidden_frame" id="hidden_frame" src="" width="0" height="0" frameborder="0" style="position: absolute;"></iframe>

    <form method="post" name="form" id="ruleForm" action="/start_apply.htm" target="hidden_frame">
    <input type="hidden" name="current_page" value="vpnsrv.asp">
    <input type="hidden" name="next_page" value="">
    <input type="hidden" name="next_host" value="">
    <input type="hidden" name="sid_list" value="LANHostConfig;PPPConnection;">
    <input type="hidden" name="group_id" value="VPNSACLList">
    <input type="hidden" name="action_mode" value="">
    <input type="hidden" name="action_script" value="">
    <input type="hidden" name="flag" value="">
    <input type="hidden" name="vpns_num_x_0" value="<% nvram_get_x("", "vpns_num_x"); %>" readonly="1" />

    <div class="container-fluid">
        <div class="row-fluid">
             <div class="span3">
                <!--Sidebar content-->
                  <!--=====Beginning of Main Menu=====-->
                  <div class="well sidebar-nav side_nav" style="padding: 0px;">
                      <ul id="mainMenu" class="clearfix"></ul>
                      <ul class="clearfix">
                          <li>
                              <div id="subMenu" class="accordion"></div>
                          </li>
                      </ul>
                  </div>
             </div>

             <div class="span9">
                <div class="box well grad_colour_dark_blue">
                    <div id="tabMenu"></div>
                    <h2 class="box_head round_top"><#menu2#></h2>

                    <div class="round_bottom">

                        <div id="wg2_server_panel" style="display:none">
                            <ul id="wg2_tabs" class="nav nav-tabs">
                                <li class="active"><a href="#wg2_settings" aria-controls="wg2_settings" aria-current="true"><#Settings#></a></li>
                                <li><a href="#wg2_accounts" aria-controls="wg2_accounts"><#VPNS_Accnt#></a></li>
                                <li><a href="#wg2_connected" aria-controls="wg2_connected"><#ConClients#></a></li>
                            </ul>
                            <table class="table vpn-server-settings" id="wg2_settings">
                                <colgroup><col><col></colgroup>
                                <tr><th width="50%" scope="row"><#VPNS_Enable#></th><td><button type="button" class="wg2-toggle wg2-classic-switch" id="wg2_enable" role="switch" aria-checked="false" aria-label="<#VPNS_Enable#>" disabled onclick="toggleWg2Option(this);"><span class="wg2-on" aria-hidden="true">ON</span><span class="wg2-off" aria-hidden="true">OFF</span></button></td></tr>
                                <tr><td colspan="2">
                                    <div>WireGuard (wg2) · <span id="wg2_server_status" role="status"></span></div>
                                    <div><#WG2LastHandshake#>: <span id="wg2_last_handshake"></span></div>
                                    <button id="wg2_status_refresh" type="button" class="btn" onclick="refreshWg2Status();"><#WG2Refresh#></button>
                                </td></tr>
                                <tr><th colspan="2" style="background-color:#E3E3E3"><#VPNS_Base#></th></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_port"><#OVPN_Port#> (UDP)</label></th><td><input id="wg2_port" type="text" inputmode="numeric" maxlength="5" value="51821"> <span class="vpn-field-hint">[ 1..65535 ]</span> <button id="wg2_init" type="button" class="btn"
                                        onclick="initWg2Profile();"><#WG2Init#></button></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_dns"><#WG2ClientExportDns#></label></th><td><input id="wg2_dns" type="text" maxlength="66" placeholder="8.8.8.8, 1.1.1.1" oninput="clearWg2Export();"></td></tr>
                                <tr><th scope="row"><label for="wg2_router_dns"><#WG2RouterDns#></label></th><td><button type="button" class="wg2-toggle wg2-classic-switch" id="wg2_router_dns" role="switch" aria-checked="false" aria-label="<#WG2RouterDns#>" onclick="toggleWg2Option(this);" disabled><span class="wg2-on" aria-hidden="true">ON</span><span class="wg2-off" aria-hidden="true">OFF</span></button></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_private_key_indicator"><#WG_Private_key#></label></th><td><div class="wg2-key-controls"><input id="wg2_private_key_indicator" type="text" readonly> <button id="wg2_rotate_key" type="button" class="btn btn-mini" onclick="rotateWg2Key();"><#CTL_refresh#></button></div></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_public_key"><#WG_Public_key#></label></th><td><div class="wg2-key-controls"><input id="wg2_public_key" type="text" class="input" readonly> <button id="wg2_copy_key" type="button" class="btn btn-mini" disabled onclick="copyWg2PublicKey();"><#CTL_copy#></button></div><span id="wg2_public_key_status" role="status"></span></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_mtu">MTU</label></th><td><input id="wg2_mtu" type="number" min="1000" max="1420" value="1420"> <span class="vpn-field-hint">[ 1000..1420 ]</span></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_endpoint"><#WG2ExportEndpoint#></label></th><td><input id="wg2_endpoint" type="text" maxlength="253" oninput="clearWg2Export();"></td></tr>
                                <tr><th colspan="2" style="background-color:#E3E3E3"><#VPNS_CTun#></th></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_address"><#WG2TunnelAddress#></label></th><td><input id="wg2_address" type="text" maxlength="15" disabled oninput="updateWg2AddressSummary();"></td></tr>
                                <tr><th scope="row"><label for="wg2_prefix"><#IPConnection_x_ExternalSubnetMask_itemname#></label></th><td><select id="wg2_prefix" disabled onchange="updateWg2AddressSummary();"><option value="1">1 (128.0.0.0)</option><option value="2">2 (192.0.0.0)</option><option value="3">3 (224.0.0.0)</option><option value="4">4 (240.0.0.0)</option><option value="5">5 (248.0.0.0)</option><option value="6">6 (252.0.0.0)</option><option value="7">7 (254.0.0.0)</option><option value="8">8 (255.0.0.0)</option><option value="9">9 (255.128.0.0)</option><option value="10">10 (255.192.0.0)</option><option value="11">11 (255.224.0.0)</option><option value="12">12 (255.240.0.0)</option><option value="13">13 (255.248.0.0)</option><option value="14">14 (255.252.0.0)</option><option value="15">15 (255.254.0.0)</option><option value="16">16 (255.255.0.0)</option><option value="17">17 (255.255.128.0)</option><option value="18">18 (255.255.192.0)</option><option value="19">19 (255.255.224.0)</option><option value="20">20 (255.255.240.0)</option><option value="21">21 (255.255.248.0)</option><option value="22">22 (255.255.252.0)</option><option value="23">23 (255.255.254.0)</option><option value="24">24 (255.255.255.0)</option><option value="25">25 (255.255.255.128)</option><option value="26">26 (255.255.255.192)</option><option value="27">27 (255.255.255.224)</option><option value="28">28 (255.255.255.240)</option><option value="29">29 (255.255.255.248)</option><option value="30">30 (255.255.255.252)</option><option value="31">31 (255.255.255.254)</option><option value="32">32 (255.255.255.255)</option></select></td></tr>
                                <tr><th scope="row"><#WG2NetworkAddress#></th><td id="wg2_network"></td></tr>
                                <tr><th scope="row"><label for="wg2_access"><#VPNS_ACtl#></label></th><td><select id="wg2_access" class="input" disabled><option value="full"><#VPNS_ACtl_Item1#></option><option value="lan"><#VPNS_ACtl_Item3#></option><option value="internet"><#VPNS_ACtl_Item4#></option><option value="none"><#checkbox_No#></option></select></td></tr>
                                <tr><th colspan="2" style="background-color:#E3E3E3"><#VPNS_PInfo#></th></tr>
                                <tr><th width="50%" scope="row"><#VPNS_VAddr#></th><td id="wg2_server_ip"></td></tr>
                                <tr><th scope="row"><#VPNS_VPool#></th><td id="wg2_client_pool"></td></tr>
                                <tr><td colspan="2" class="vpn-settings-actions"><button id="wg2_apply" type="button" class="btn btn-primary" disabled
                                        onclick="applyWg2Settings();"><#CTL_apply#></button> <span id="wg2_apply_result" role="status"></span></td></tr></table>
                            <div id="wg2_accounts" hidden>
                              <div class="alert alert-info" style="margin:10px;"><#WG2AccessScope#></div>
                              <span id="wg2_peer_list" class="wg2-peer-list-status" role="status"></span>
                              <div style="overflow-x:auto">
                              <table class="table table-bordered wg2-peer-table">
                                <caption><#WG2ListPeers#></caption>
                                <colgroup><col><col><col><col></colgroup>
                                <thead><tr><th scope="col"><#WG2PeerName#></th><th scope="col"><#WG2PeerKey#></th><th scope="col"><#WG2PeerAddress#></th><th scope="col"><#WG2PeerActions#></th></tr></thead>
                                <tbody id="wg2_peer_form">
                                  <tr>
                                    <td><input id="wg2_peer_name" type="text" maxlength="32" aria-label="<#WG2PeerName#>"><input id="wg2_peer_original_key" type="hidden"></td>
                                    <td><input id="wg2_peer_public_key" oninput="clearWg2Export();" type="text" maxlength="44" spellcheck="false" aria-label="<#WG2PeerKey#>" aria-describedby="wg2_peer_key_hint"><p class="help-block" id="wg2_peer_key_hint"><#WG2PeerKeyHint#></p></td>
                                    <td><input id="wg2_peer_address" type="text" maxlength="18" aria-label="<#WG2PeerAddress#>"></td>
                                    <td class="wg2-peer-actions"><button id="wg2_peer_add" type="button" class="btn"
                                        onclick="updateWg2Peer(false);"><i class="icon icon-plus" aria-hidden="true"></i> <span id="wg2_peer_submit_label"><#CTL_add#></span></button> <button id="wg2_peer_remove" type="button" class="btn" disabled
                                        onclick="updateWg2Peer(true);"><#WG2PeerRemove#></button> <button type="button" class="btn" onclick="resetWg2PeerEditor();"><#CTL_Cancel#></button><span id="wg2_peer_result" role="status"></span></td>
                                  </tr>
                                </tbody>
                                <tbody id="wg2_saved_rows"></tbody>
                              </table>
                              </div>
                              <table class="table"><tr><th colspan="2" style="background-color:#E3E3E3">VPN QR / .conf</th></tr>
                                <tr><th width="50%" scope="row"><#WG2FullTunnel#></th><td><button type="button" class="wg2-toggle wg2-classic-switch" id="wg2_full_tunnel" role="switch" aria-checked="false" aria-label="<#WG2FullTunnel#>" onclick="toggleWg2Option(this);"><span class="wg2-on" aria-hidden="true">ON</span><span class="wg2-off" aria-hidden="true">OFF</span></button></td></tr>
                                <tr><th width="50%" scope="row"><label for="wg2_client_private"><#WG2ClientPrivate#></label></th><td><input id="wg2_client_private" oninput="clearWg2Export();" type="password" maxlength="44" autocomplete="off" disabled> <button id="wg2_export_download" type="button" class="btn" disabled onclick="exportWg2Client(false);">.conf</button> <button id="wg2_export_show_qr" type="button" class="btn" disabled onclick="exportWg2Client(true);">QR</button> <button id="wg2_export_hide" type="button" class="btn" hidden onclick="hideWg2Export();"><#WRVPNQRHide#></button> <span id="wg2_export_status" role="status"></span> <div id="wg2_export_qr" style="background:white;padding:16px;display:inline-block"></div></td></tr>

                            </table>
                            </div>
                            <div id="wg2_connected" hidden>
                                <p><#WG2RecentPeers#></p>
                                <button id="wg2_refresh_peers" type="button" class="btn" onclick="refreshWg2Peers();"><#WG2Refresh#></button>
                                <span id="wg2_connected_list" role="status"></span>
                                <div style="overflow-x:auto">
                                    <table class="table table-bordered">
                                        <thead><tr>
                                            <th scope="col"><#WG_Public_key#></th>
                                            <th scope="col"><#IPRemote#></th>
                                            <th scope="col"><#WG2LastHandshake#></th>
                                            <th scope="col"><#WG2PeerStatus#></th>
                                        </tr></thead>
                                        <tbody id="wg2_connected_rows"></tbody>
                                    </table>
                                </div>
                            </div>
                        </div>

                        <div>
                            <ul class="nav nav-tabs" style="margin-bottom: 10px;">
                                <li class="active">
                                    <a id="tab_vpns_cfg" href="#cfg"><#Settings#></a>
                                </li>
                                <li>
                                    <a id="tab_vpns_ssl" style="display:none" href="#ssl"><#OVPN_Cert#></a>
                                </li>
                                <li>
                                    <a id="tab_vpns_acl" style="display:none" href="#acl"><#VPNS_Accnt#></a>
                                </li>
                                <li>
                                    <a id="tab_vpns_cli" style="display:none" href="#cli"><#ConClients#></a>
                                </li>
                            </ul>
                        </div>

                        <div id="wnd_vpns_cfg">
                            <div class="alert alert-info" style="margin: 10px;"><#VPNS_Info#></div>
                            <table class="table vpn-server-settings">
                                <colgroup><col><col></colgroup>
                                <tr>
                                    <th width="50%" style="padding-bottom: 0px; border-top: 0 none;"><#VPNS_Enable#></th>
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <div class="main_itoggle">
                                            <div id="vpns_enable_on_of">
                                                <input type="checkbox" id="vpns_enable_fake" <% nvram_match_x("", "vpns_enable", "1", "value=1 checked"); %><% nvram_match_x("", "vpns_enable", "0", "value=0"); %>>
                                            </div>
                                        </div>
                                            <div style="position: absolute; margin-left: -10000px;">
                                            <input type="radio" name="vpns_enable" id="vpns_enable_1" class="input" value="1" onclick="change_vpns_enabled();" <% nvram_match_x("", "vpns_enable", "1", "checked"); %>><#checkbox_Yes#>
                                            <input type="radio" name="vpns_enable" id="vpns_enable_0" class="input" value="0" onclick="change_vpns_enabled();" <% nvram_match_x("", "vpns_enable", "0", "checked"); %>><#checkbox_No#>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                            <table class="table" id="tbl_vpn_config" style="display:none">
                                <tr>
                                    <th colspan="2" style="background-color: #E3E3E3;"><#VPNS_Base#></th>
                                </tr>
                                <tr>
                                    <th width="50%"><#VPNS_Type#></th>
                                    <td>
                                        <select name="vpns_type" id="vpns_type" class="input" onchange="change_vpns_type();">
                                            <option value="0" <% nvram_match_x("", "vpns_type", "0","selected"); %>>PPTP</option>
                                            <option value="1" <% nvram_match_x("", "vpns_type", "1","selected"); %>>L2TP (w/o IPSec)</option>
                                            <option value="2" <% nvram_match_x("", "vpns_type", "2","selected"); %>>OpenVPN</option>
                                            <option value="3" <% nvram_match_x("", "vpns_type", "3","selected"); %>>Wireguard</option>
                                        </select>
                                        <span id="certs_hint" style="display:none" class="label label-warning"><#OVPN_Hint#></span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_auth">
                                    <th><#VPNS_Auth#></th>
                                    <td>
                                        <select name="vpns_auth" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_auth", "0","selected"); %>>MS-CHAPv2 (*)</option>
                                            <option value="1" <% nvram_match_x("", "vpns_auth", "1","selected"); %>>MS-CHAPv2 & CHAP</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_mppe">
                                    <th><#VPNS_Ciph#></th>
                                    <td>
                                        <select name="vpns_mppe" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_mppe", "0","selected"); %>>Auto</option>
                                            <option value="1" <% nvram_match_x("", "vpns_mppe", "1","selected"); %>>MPPE-128 (*)</option>
                                            <option value="2" <% nvram_match_x("", "vpns_mppe", "2","selected"); %>>MPPE-40</option>
                                            <option value="3" <% nvram_match_x("", "vpns_mppe", "3","selected"); %>>No encryption</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_mtu">
                                    <th>MTU:</th>
                                    <td>
                                        <input type="text" maxlength="4" size="5" name="vpns_mtu" class="input" value="<% nvram_get_x("", "vpns_mtu"); %>" onkeypress="return is_number(this,event);"/>
                                        &nbsp;<span style="color:#888;">[1000..1460]</span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_mru">
                                    <th>MRU:</th>
                                    <td>
                                        <input type="text" maxlength="4" size="5" name="vpns_mru" class="input" value="<% nvram_get_x("", "vpns_mru"); %>" onkeypress="return is_number(this,event);"/>
                                        &nbsp;<span style="color:#888;">[1000..1460]</span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_mode" style="display:none">
                                    <th><#OVPN_Mode#></th>
                                    <td>
                                        <select name="vpns_ov_mode" class="input" onchange="change_vpns_vnet_enable();">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_mode", "0","selected"); %>>L2 - TAP (Ethernet)</option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_mode", "1","selected"); %>>L3 - TUN (IP)</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_prot" style="display:none">
                                    <th><#OVPN_Prot#></th>
                                    <td>
                                        <select name="vpns_ov_prot" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_prot", "0","selected"); %>>UDP over IPv4 (*)</option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_prot", "1","selected"); %>>TCP over IPv4</option>
                                            <option value="2" <% nvram_match_x("", "vpns_ov_prot", "2","selected"); %>>UDP over IPv6</option>
                                            <option value="3" <% nvram_match_x("", "vpns_ov_prot", "3","selected"); %>>TCP over IPv6</option>
                                            <option value="4" <% nvram_match_x("", "vpns_ov_prot", "4","selected"); %>>UDP both</option>
                                            <option value="5" <% nvram_match_x("", "vpns_ov_prot", "5","selected"); %>>TCP both</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_port" style="display:none">
                                    <th><#OVPN_Port#></th>
                                    <td>
                                        <input type="text" maxlength="5" size="5" name="vpns_ov_port" class="input" value="<% nvram_get_x("", "vpns_ov_port"); %>" onkeypress="return is_number(this,event);"/>
                                        &nbsp;<span style="color:#888;">[ 1194 ]</span>
                                    </td>
                                </tr>

                                <tr id="row_vpns_wg_port" style="display:none">
                                    <th><#OVPN_Port#></th>
                                    <td>
                                        <input type="text" maxlength="5" size="5" name="vpns_wg_port" class="input" value="<% nvram_get_x("", "vpns_wg_port"); %>" onkeypress="return is_number(this,event);"/>
                                        &nbsp;<span style="color:#888;">[ 51820 ]</span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_wg_private" style="display:none">
                                    <th><a class="help_tooltip" href="javascript:void(0);" onmouseover="openTooltip(this,26,2);"><#WG_Private_key#>:</a></th>
                                    <td>
                                        <input style="-webkit-text-security: disc;" onfocus="vpns_wg_private.style='-webkit-text-security: unset;'" onblur="vpns_wg_private.style='-webkit-text-security: disc;'; wg_pubkey();" type="text" maxlength="44" size="5" name="vpns_wg_private" class="input" value="<% nvram_get_x("", "vpns_wg_private"); %>"/>
                                        <input type="button" class="btn btn-mini" style="outline:0" onclick="wg_genkey();" value="<#CTL_refresh#>"/>
                                    </td>
                                </tr>
                                <tr id="row_vpns_wg_public" style="display:none">
                                    <th><#WG_Public_key#>:</th>
                                    <td>
                                        <input readonly type="text" maxlength="44" size="5" name="vpns_wg_public" class="input" value="<% nvram_get_x("", "vpns_wg_public"); %>"/>
                                        <input type="button" class="btn btn-mini" style="outline:0" onclick="document.form.vpns_wg_public.select(); document.execCommand('copy');" value="<#CTL_copy#>"/>
                                    </td>
                                </tr>
                                <tr id="row_vpns_wg_mtu" style="display:none">
                                    <th><#PPPConnection_x_PPPoEMTU_itemname#></th>
                                    <td>
                                        <input type="text" name="vpns_wg_mtu" class="input" maxlength="5" size="32" value="<% nvram_get_x("", "vpns_wg_mtu"); %>" onKeyPress="return is_number(this,event);"/>
                                        &nbsp;<span style="color:#888;">[ 1000..1420 ]</span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_wg_ext_addr" style="display:none">
                                    <th><a class="help_tooltip" href="javascript:void(0);" onmouseover="openTooltip(this,26,1);"><#WG_External_address#>:</a></th>
                                    <td>
                                        <input type="text" maxlength="64" size="5" name="vpns_wg_ext_addr" class="input" value="<% nvram_get_x("", "vpns_wg_ext_addr"); %>"/>
                                    </td>
                                </tr>

                                <tr id="row_vpns_ov_mdig" style="display:none">
                                    <th><#VPNS_Auth#></th>
                                    <td>
                                        <select name="vpns_ov_mdig" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_mdig", "0","selected"); %>>[MD5] MD-5, 128 bit</option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_mdig", "1","selected"); %>>[SHA1] SHA-1, 160 bit (*)</option>
                                            <option value="2" <% nvram_match_x("", "vpns_ov_mdig", "2","selected"); %>>[SHA224] SHA-224, 224 bit</option>
                                            <option value="3" <% nvram_match_x("", "vpns_ov_mdig", "3","selected"); %>>[SHA256] SHA-256, 256 bit</option>
                                            <option value="4" <% nvram_match_x("", "vpns_ov_mdig", "4","selected"); %>>[SHA384] SHA-384, 384 bit</option>
                                            <option value="5" <% nvram_match_x("", "vpns_ov_mdig", "5","selected"); %>>[SHA512] SHA-512, 512 bit</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_ciph" style="display:none">
                                    <th><#VPNS_Ciph#></th>
                                    <td>
                                        <select name="vpns_ov_ciph" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_ciph", "0","selected"); %>>[none]</option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_ciph", "1","selected"); %>>[DES-CBC] DES, 64 bit</option>
                                            <option value="2" <% nvram_match_x("", "vpns_ov_ciph", "2","selected"); %>>[DES-EDE-CBC] 3DES, 128 bit</option>
                                            <option value="3" <% nvram_match_x("", "vpns_ov_ciph", "3","selected"); %>>[BF-CBC] Blowfish, 128 bit (*)</option>
                                            <option value="4" <% nvram_match_x("", "vpns_ov_ciph", "4","selected"); %>>[AES-128-CBC] AES, 128 bit</option>
                                            <option value="5" <% nvram_match_x("", "vpns_ov_ciph", "5","selected"); %>>[AES-192-CBC] AES, 192 bit</option>
                                            <option value="6" <% nvram_match_x("", "vpns_ov_ciph", "6","selected"); %>>[DES-EDE3-CBC] 3DES, 192 bit</option>
                                            <option value="7" <% nvram_match_x("", "vpns_ov_ciph", "7","selected"); %>>[DESX-CBC] DES-X, 192 bit</option>
                                            <option value="8" <% nvram_match_x("", "vpns_ov_ciph", "8","selected"); %>>[AES-256-CBC] AES, 256 bit</option>
                                            <option value="9" <% nvram_match_x("", "vpns_ov_ciph", "9","selected"); %>>[CAMELLIA-128-CBC] CAM, 128 bit</option>
                                            <option value="10" <% nvram_match_x("", "vpns_ov_ciph", "10","selected"); %>>[CAMELLIA-192-CBC] CAM, 192 bit</option>
                                            <option value="11" <% nvram_match_x("", "vpns_ov_ciph", "11","selected"); %>>[CAMELLIA-256-CBC] CAM, 256 bit</option>
                                            <option value="12" <% nvram_match_x("", "vpns_ov_ciph", "12","selected"); %>>[AES-128-GCM] AES-GCM, 128 bit</option>
                                            <option value="13" <% nvram_match_x("", "vpns_ov_ciph", "13","selected"); %>>[AES-192-GCM] AES-GCM, 192 bit</option>
                                            <option value="14" <% nvram_match_x("", "vpns_ov_ciph", "14","selected"); %>>[AES-256-GCM] AES-GCM, 256 bit</option>
                                            <option value="15" <% nvram_match_x("", "vpns_ov_ciph", "15","selected"); %>>[CHACHA20-POLY1305], 256 bit</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_ncp_clist" style="display:none">
                                    <th><#OVPN_NCP_clist#></th>
                                    <td>
                                        <input type="text" maxlength="256" size="15" name="vpns_ov_ncp_clist" class="input" style="width: 286px;" value="<% nvram_get_x("", "vpns_ov_ncp_clist"); %>" onkeypress="return is_string(this,event);"/>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_compress" style="display:none">
                                    <th><#OVPN_COMPRESS#></th>
                                    <td>
                                        <select name="vpns_ov_compress" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_compress", "0","selected"); %>><#btn_Disable#></option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_compress", "1","selected"); %>><#checkbox_No#></option>
                                            <option value="2" <% nvram_match_x("", "vpns_ov_compress", "2","selected"); %>><#OVPN_COMPRESS_Item2#> (*)</option>
                                            <option value="3" <% nvram_match_x("", "vpns_ov_compress", "3","selected"); %>><#OVPN_COMPRESS_Item3#></option>
                                            <option value="4" <% nvram_match_x("", "vpns_ov_compress", "4","selected"); %>><#OVPN_COMPRESS_Item4#></option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_atls" style="display:none" onchange="change_vpns_ov_atls();">
                                    <th><#OVPN_HMAC#></th>
                                    <td>
                                        <select name="vpns_ov_atls" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_atls", "0","selected"); %>><#checkbox_No#></option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_atls", "1","selected"); %>><#OVPN_HMAC_Item1#></option>
                                            <option value="2" <% nvram_match_x("", "vpns_ov_atls", "2","selected"); %>><#OVPN_HMAC_Item2#></option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_tcv2" style="display:none" onchange="change_vpns_ov_tcv2();">
                                    <th><#OVPN_USE_TCV2#></th>
                                    <td>
                                        <select name="vpns_ov_tcv2" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_tcv2", "0","selected"); %>><#checkbox_No#></option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_tcv2", "1","selected"); %>><#OVPN_USE_TCV2_ItemS#></option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_conf" style="display:none">
                                    <td colspan="2" style="padding-bottom: 15px;">
                                        <a href="javascript:spoiler_toggle('spoiler_vpns_ov_conf')"><span><#OVPN_User#></span></a>
                                        <div id="spoiler_vpns_ov_conf" style="display:none;">
                                            <textarea rows="16" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.server.conf" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.server.conf",""); %></textarea>
                                        </div>
                                    </td>
                                </tr>
                                <tr id="row_vpns_script">
                                    <td colspan="2" style="padding-bottom: 15px;">
                                        <a href="javascript:spoiler_toggle('spoiler_script')"><span><#RunPostVPNS#></span></a>
                                        <div id="spoiler_script" style="display:none;">
                                            <textarea rows="16" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="scripts.vpns_client_script.sh" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("scripts.vpns_client_script.sh",""); %></textarea>
                                        </div>
                                    </td>
                                </tr>
                                <tr>
                                    <th colspan="2" style="background-color: #E3E3E3;"><#VPNS_CTun#></th>
                                </tr>
                                <tr id="row_vpns_vuse" style="display:none">
                                    <th><#VPNS_VUse#></th>
                                    <td>
                                        <select name="vpns_vuse" class="input" onchange="change_vpns_vnet_enable();">
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_vnet" style="display:none">
                                    <th><#VPNS_VNet#></th>
                                    <td>
                                        <input type="text" maxlength="15" class="input" size="15" name="vpns_vnet" value="<% nvram_get_x("", "vpns_vnet"); %>" onKeyPress="return is_ipaddr(this,event);">
                                        &nbsp;<span style="color:#888;">[ 10.8.0.0 ]</span>
                                    </td>
                                </tr>
                                <tr id="row_vpns_cast">
                                    <th><#VPNS_Cast#></th>
                                    <td align="left">
                                        <select name="vpns_cast" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_cast", "0","selected"); %>><#checkbox_No#> (*)</option>
                                            <option value="1" <% nvram_match_x("", "vpns_cast", "1","selected"); %>>LAN to VPN</option>
                                            <option value="2" <% nvram_match_x("", "vpns_cast", "2","selected"); %>>VPN to LAN</option>
                                            <option value="3" <% nvram_match_x("", "vpns_cast", "3","selected"); %>>Both directions</option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_ov_rdgw" style="display:none">
                                    <th><#OVPN_RdGw#></th>
                                    <td>
                                        <select name="vpns_ov_rdgw" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_ov_rdgw", "0","selected"); %>><#checkbox_No#> (*)</option>
                                            <option value="1" <% nvram_match_x("", "vpns_ov_rdgw", "1","selected"); %>><#checkbox_Yes#></option>
                                        </select>
                                    </td>
                                </tr>
                                <tr id="row_vpns_actl">
                                    <th style="padding-bottom: 0px;"><#VPNS_ACtl#></th>
                                    <td style="padding-bottom: 0px;">
                                        <select name="vpns_actl" class="input">
                                            <option value="0" <% nvram_match_x("", "vpns_actl", "0","selected"); %>><#VPNS_ACtl_Item0#></option>
                                            <option value="1" <% nvram_match_x("", "vpns_actl", "1","selected"); %>><#VPNS_ACtl_Item1#></option>
                                            <option value="2" <% nvram_match_x("", "vpns_actl", "2","selected"); %>><#VPNS_ACtl_Item2#></option>
                                            <option value="3" <% nvram_match_x("", "vpns_actl", "3","selected"); %>><#VPNS_ACtl_Item3#></option>
                                            <option value="4" <% nvram_match_x("", "vpns_actl", "4","selected"); %>><#VPNS_ACtl_Item4#></option>
                                        </select>
                                    </td>
                                </tr>
                            </table>
                            <table class="table" id="tbl_vpn_pool" style="display:none">
                                <tr>
                                    <th colspan="2" style="background-color: #E3E3E3;"><#VPNS_PInfo#></th>
                                </tr>
                                <tr>
                                    <th width="50%"><#VPNS_VAddr#></th>
                                    <td>
                                        <span id="vpnip0"></span>
                                    </td>
                                </tr>
                                <tr id="row_lan_dhcp">
                                    <th><#VPNS_LPool#></th>
                                    <td>
                                        <span><% nvram_get_x("", "dhcp_start"); %></span>
                                        <span>&nbsp;~&nbsp;</span>
                                        <span><% nvram_get_x("", "dhcp_end"); %></span>
                                    </td>
                                </tr>
                                <tr id="row_pool_edit">
                                    <th><#VPNS_VPool#></th>
                                    <td>
                                        <span id="lanip1"></span>
                                        <input type="text" maxlength="3" size="2" name="vpns_cli0" value="<% nvram_get_x("", "vpns_cli0"); %>" style="width: 25px;" onKeyPress="return is_number(this,event);"/>
                                        <span>&nbsp;~&nbsp;</span>
                                        <span id="lanip2"></span>
                                        <input type="text" maxlength="3" size="2" name="vpns_cli1" value="<% nvram_get_x("", "vpns_cli1"); %>" style="width: 25px;" onKeyPress="return is_number(this,event);"/>
                                    </td>
                                </tr>
                                <tr id="row_pool_view">
                                    <th><#VPNS_VPool#></th>
                                    <td>
                                        <span id="vpnip1"></span>
                                        <span>&nbsp;~&nbsp;</span>
                                        <span id="vpnip2"></span>
                                    </td>
                                </tr>
                            </table>
                            <table class="table">
                                <tr>
                                    <td style="border: 0 none; padding: 0px;"><center><input name="button" type="button" class="btn btn-primary" style="width: 219px" onclick="applyRule();" value="<#CTL_apply#>"/></center></td>
                                </tr>
                            </table>
                        </div>

                        <div id="wnd_vpns_ssl" style="display:none">
                            <table class="table" style="margin-bottom: 0px;" id="tbl_vpns_gen" style="display:none">
                                <tr>
                                    <td align="right" style="border-top: 0 none; padding-top: 0px; text-align:right;">
                                        <span class="caption-bold">Server CN:</span>
                                        <input id="vpns_gen_cn" type="text" maxlength="32" size="10" style="width: 105px;" placeholder="OpenVPN Server" onKeyPress="return is_string(this,event);"/>
                                    </td>
                                    <td align="left" style="border-top: 0 none; padding-top: 0px;">
                                        <span class="caption-bold">Bits:</span>
                                        <select id="vpns_gen_rb" class="input" style="width: 108px;">
                                            <option value="1024">RSA 1024 (*)</option>
                                            <option value="2048">RSA 2048</option>
                                            <option value="4096">RSA 4096</option>
                                            <option value="prime256v1">EC P-256</option>
                                            <option value="secp384r1">EC P-384</option>
                                            <option value="secp521r1">EC P-521</option>
                                            <option value="ed25519">EC ED25519</option>
                                            <option value="ed448">EC ED448</option>
                                        </select>
                                    </td>
                                    <td align="left" style="border-top: 0 none; padding-top: 0px;">
                                        <span class="caption-bold">Days valid:</span>
                                        <input id="vpns_gen_dv" type="text" maxlength="5" size="10" style="width: 35px;" value="365" onKeyPress="return is_number(this,event);"/>
                                    </td>
                                    <td align="left" style="border-top: 0 none; padding-top: 0px;">
                                        <input id="vpns_gen_bn" type="button" class="btn" style="width: 145px; outline:0" onclick="create_server_cert();" value="<#VPNS_GenNew#>"/>
                                    </td>
                                </tr>
                                <tr id="row_vpns_exp" style="display:none">
                                    <td align="right" style="text-align:right;">
                                        <span class="caption-bold">Client CN:</span>
                                        <input id="vpns_exp_cn" type="text" maxlength="32" size="10" style="width: 105px;" placeholder="client@ovpn" onKeyPress="return is_string(this,event);"/>
                                    </td>
                                    <td align="left">
                                        <span class="caption-bold">Bits:</span>
                                        <select id="vpns_exp_rb" class="input" style="width: 108px;">
                                            <option value="1024">RSA 1024 (*)</option>
                                            <option value="2048">RSA 2048</option>
                                            <option value="4096">RSA 4096</option>
                                            <option value="prime256v1">EC P-256</option>
                                            <option value="secp384r1">EC P-384</option>
                                            <option value="secp521r1">EC P-521</option>
                                            <option value="ed25519">EC ED25519</option>
                                            <option value="ed448">EC ED448</option>
                                        </select>
                                    </td>
                                    <td align="left">
                                        <span class="caption-bold">Days valid:</span>
                                        <input id="vpns_exp_dv" type="text" maxlength="5" size="10" style="width: 35px;" value="365" onKeyPress="return is_number(this,event);"/>
                                    </td>
                                    <td align="left">
                                        <input id="vpns_exp_bn" type="button" class="btn" style="width: 145px; outline:0" onclick="export_client_ovpn('');" value="<#VPNS_Export#>"/>
                                    </td>
                                </tr>
                                <tr>
                                    <td colspan="4" style="padding-bottom: 0px;"></td>
                                </tr>
                            </table>
                            <table class="table">
                                <tr>
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">Root CA Certificate (ca.crt):</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.ca.crt" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.ca.crt",""); %></textarea>
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">Diffie-Hellman PEM (dh1024.pem):</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="4096" class="span12" name="ovpnsvr.dh1024.pem" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.dh1024.pem",""); %></textarea>
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">Server Certificate (server.crt):</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.server.crt" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.server.crt",""); %></textarea>
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">Server Private Key (server.key) - secret:</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.server.key" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.server.key",""); %></textarea>
                                    </td>
                                </tr>
                                <tr id="row_ta_key">
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">TLS Auth/Crypt Key (ta.key/tc.key) - secret:</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.ta.key" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.ta.key",""); %></textarea>
                                    </td>
                                </tr>
                                <tr id="row_stc2_key">
                                    <td style="padding-bottom: 0px; border-top: 0 none;">
                                        <span class="caption-bold">TLS Crypt v2 Key (stc2.key) - secret:</span>
                                        <textarea rows="4" wrap="off" spellcheck="false" maxlength="8192" class="span12" name="ovpnsvr.stc2.key" style="resize: vertical; font-family:'Courier New'; font-size:12px;"><% nvram_dump("ovpnsvr.stc2.key",""); %></textarea>
                                    </td>
                                </tr>
                            </table>
                            <table class="table">
                                <tr>
                                    <td style="border: 0 none;"><center><input name="button2" type="button" class="btn btn-primary" style="width: 219px" onclick="applyRule();" value="<#CTL_apply#>"/></center></td>
                                </tr>
                            </table>
                        </div>

                        <div id="wnd_vpns_acl" style="display:none">
                            <div id="div_acl_info" class="alert alert-info" style="margin: 10px;"></div>
                            <table class="table">
                                <tr>
                                    <th width="120px" style="border-top: 0 none;"><#VPNS_CName#>:</th>
                                    <th width="170px" style="border-top: 0 none; padding-left: 0; padding-right: 0;" id="col_pass"><#ISP_Authentication_pass#></th>
                                    <th width="116px" style="border-top: 0 none; padding-right: 0;"><#VPNS_FixIP#></th>
                                    <th width="240px" style="border-top: 0 none; padding-right: 2; padding-left: 0;"><#VPNS_RNet#></th>
                                    <th width="30px"  style="border-top: 0 none;">&nbsp;</th>
                                </tr>
                                <tr>
                                    <td>
                                        <input type="text" size="14" class="span12" autocomplete="off" maxlength="32" name="vpns_user_x_0" value="<% nvram_get_x("", "vpns_user_x_0"); %>" onkeypress="return is_string(this,event);" />
                                    </td>
                                    <td id="td_client_genkey" style="padding-left: 0; padding-right: 0;" class="input-append">
                                        <input style="width: 134px" type="text" size="10" class="input" autocomplete="off" maxlength="44" name="vpns_pass_x_0" onkeypress="return is_string(this,event);" />
                                        <button id="button_client_genkey" type="button" class="btn" style="margin-left: -5px; display: none; width: 6px; background-image: icon-refresh; outline: 0;" onclick="wg_client_genkey();"><i style="margin-left: -7px; margin-top: 1px" class="icon-refresh"></i></button>
                                    </td>
                                    <td style="padding-right: 0;">
                                        <span id="vpnip3"></span><input type="text" placeholder="2" size="2" maxlength="3" style="width: 22px;" name="vpns_addr_x_0" value="<% nvram_get_x("", "vpns_addr_x_0"); %>" onkeypress="return is_number(this,event);" />
                                    </td>
                                    <td style="padding-right: 0; padding-left: 0;">
                                        <input type="text" size="14" maxlength="15" style="width: 92px;" name="vpns_rnet_x_0" value="<% nvram_get_x("", "vpns_rnet_x_0"); %>" onkeypress="return is_ipaddr(this,event);" />&nbsp;/
                                        <input type="text" size="14" maxlength="15" style="width: 92px;" name="vpns_rmsk_x_0" value="<% nvram_get_x("", "vpns_rmsk_x_0"); %>" onkeypress="return is_ipaddr(this,event);" />
                                    </td>
                                    <td>
                                        <button class="btn" type="submit" onclick="return markGroupACL(this, 50, ' Add ');" name="VPNSACLList2"><i class="icon icon-plus"></i></button>
                                    </td>
                                </tr>
                                <tr>
                                    <td colspan="5" style="border-top: 0 none; padding: 0px;">
                                        <div id="ACLList_Block"></div>
                                    </td>
                                </tr>
                            </table>
                            <table class="table">
                                <tr>
                                    <td style="border: 0 none;"><center><input name="button3" type="button" class="btn btn-primary" style="width: 219px" onclick="applyRule();" value="<#CTL_apply#>"/></center></td>
                                </tr>
                            </table>
                        </div>

                        <div id="wnd_vpns_cli" style="display:none">
                            <table class="table" style="width: 100%">
                                <tr>
                                    <th width="20%" style="border-top: 0 none;"><#IPLocal#></th>
                                    <th width="30%" style="border-top: 0 none;"><#IPRemote#></th>
                                    <th width="30%" style="border-top: 0 none;"><#VPNS_CName#></th>
                                    <th width="20%" style="border-top: 0 none;" id="wnd_vpns_cli_stat"><#RouterConfig_GWStaticIF_itemname#></th>
                                </tr>
                            </table>
                        </div>

                    </div>
                </div>
             </div>
        </div>
    </div>
    </form>

    <div id="footer"></div>
</div>

</body>
</html>
