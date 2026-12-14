#!/usr/bin/env python3
"""Replace the Chinese text the pinned Padavan base still ships in the image.

Runs inside the firmware build step, after every other source preparation and
before make, so earlier preparers can keep their own anchors. Log messages are
translated to English like the rest of syslog; comments are translated; the
bootstrap-table zh-CN locale is dropped so the node table uses its built-in
English strings. Every listed replacement must apply, and no Chinese may remain
in an image-bound file afterwards.

--verify-image scans trunk/romfs: text files must contain no CJK characters,
and binaries no printable UTF-8 string with CJK ideographs.
"""
import argparse
import re
import sys
from pathlib import Path

CJK = re.compile('[①-⑳　-〿㐀-䶿一-鿿'
                 '豈-﫿！-｠￠-￦]')
IDEOGRAPHS = re.compile('[一-鿿]{2,}')
SKIP_SUFFIXES = ('.png', '.gif', '.ico', '.jpg', '.bz2', '.tgz', '.gz', '.bin',
                 '.ttf', '.woff', '.woff2')

AP_CONNECT = ('"【连接 AP】"', '"AP connect"')
AP_REPEATER = ('"【AP 中继】"', '"AP repeater"')
# Brackets become ASCII below; match the blacklist entry as a fixed string.
AP_BLACKLIST = ('grep "【SSID:', 'grep -F "[SSID:')
# Remaining tag brackets in log formats; optional once the lines above apply.
AP_BRACKETS = [('【', '['), ('】', ']')]

EDITS = {
    'trunk/user/scripts/ap_script.sh': [AP_CONNECT, AP_REPEATER] + [
        ('# 修复/tmp/apc.lock一直存在，无法启动检查进程',
         '# Fix a stale /tmp/apc.lock that prevents the check process from starting'),
        ('# 避免多次启动检查进程/etc/storage/sh_ezscript.sh',
         '# Do not start the check process /etc/storage/sh_ezscript.sh more than once'),
        ('# 每隔15秒检查AP中断/连接(之前是63秒)',
         '# Check AP disconnect/connect every 15 seconds (previously 63 seconds)'),
        ('# AP中继连接守护功能。【0】 Internet互联网断线后自动搜寻；【1】 当中继信号断开时启动自动搜寻。',
         '# AP repeater watchdog: [0] scan after the Internet connection drops; [1] scan when the repeater signal drops.'),
        ('# AP连接成功条件，【0】 连上AP即可，不检查是否联网；【1】 连上AP并连上Internet互联网。',
         '# AP success condition: [0] connected to the AP, Internet not checked; [1] connected to the AP and to the Internet.'),
        ('# 【0】 自动搜寻AP，成功连接后停止搜寻；大于等于【10】时则每隔【N】秒搜寻(无线网络会瞬断一下)，直到连上最优先信号。',
         '# [0] scan for an AP and stop after a successful connection; [10] or more: scan every [N] seconds (wireless drops briefly) until the highest-priority signal is connected.'),
        ('# 如搜寻的AP不联网则列入黑名单/tmp/apblack.txt 功能 【0】关闭；【1】启动',
         '# Blacklist APs without Internet in /tmp/apblack.txt: [0] off; [1] on'),
        ('# 控制台输入【echo "" > /tmp/apblack.txt】可以清空黑名单',
         '# Run [echo "" > /tmp/apblack.txt] in a console to clear the blacklist'),
        ('# 自定义分隔符号，默认为【@】，注意:下面配置一同修改',
         '# Custom separator, default [@]; change the configuration below to match'),
        ('# 搜寻AP排序设置【0】从第一行开始（第一行的是最优先信号）；【1】不分顺序自动连接最强信号',
         '# Scan order: [0] start from the first line (the highest-priority signal); [1] connect to the strongest signal in any order'),
        ('# 【自动切换中继信号】功能 填写配置参数启动',
         '# [Automatic repeater switching] is enabled by filling in the parameters'),
        ('# 中继AP配置填写说明：', '# Repeater AP configuration:'),
        ('# 各参数用【@】分割开，如果有多个信号可回车换行继续填写即可(从第一行的参数开始搜寻)【第一行的是最优先信号】',
         '# Separate parameters with [@]; put each further signal on a new line (scanning starts from the first line) [the first line is the highest-priority signal]'),
        ('# 搜寻时无线网络会瞬断一下', '# Wireless drops briefly while scanning'),
        ('# 参数说明：', '# Parameters:'),
        ('# ①2.4Ghz或5Ghz："2"=【2.4Ghz】"5"=【5Ghz】',
         '# 1) 2.4GHz or 5GHz: "2"=[2.4GHz] "5"=[5GHz]'),
        ('# ②无线AP工作模式："3"=【AP-Client（AP被禁用）】"4"=【AP-Client + AP】（不支持WDS）',
         '# 2) Wireless AP mode: "3"=[AP-Client (AP disabled)] "4"=[AP-Client + AP] (WDS not supported)'),
        ('# ③无线AP-Client角色： "0"=【LAN bridge】"1"=【WAN (Wireless ISP)】',
         '# 3) AP-Client role: "0"=[LAN bridge] "1"=[WAN (Wireless ISP)]'),
        ('# ④中继AP 的 SSID："ASUS"', '# 4) Repeater AP SSID: "ASUS"'),
        ('# ⑤中继AP 密码："1234567890"', '# 5) Repeater AP password: "1234567890"'),
        ('# ⑥中继AP 的 MAC地址："20:76:90:20:B0:F0"【SSID有中文时需填写，不限大小写】',
         '# 6) Repeater AP MAC address: "20:76:90:20:B0:F0" [required when the SSID is not ASCII, any case]'),
        ('# 下面是信号填写例子：（删除前面的#可生效）',
         '# Example entry (remove the leading # to enable it):'),
        ('#2@4@1@ASUS_中文@1234567890@34:bd:f9:1f:d2:b1',
         '#2@4@1@ASUS_example@1234567890@34:bd:f9:1f:d2:b1'),
        ('"连接守护启动"', '"Connection watchdog started"'),
        ('#logger -t "【移除apc.lock】" "没有找到中继检查进程"',
         '#logger -t "apc.lock removal" "Repeater check process not found"'),
        ('#【1】 当中继信号断开时启动自动搜寻', '#[1] Scan when the repeater signal drops'),
        ('"连接中断，启动自动搜寻"', '"Connection lost, starting automatic scan"'),
        ('"$ap_time_check 秒后,自动搜寻 ap ,直到连上最优先信号 $rtwlt_sta_ssid_1 "',
         '"Scanning for an AP in $ap_time_check seconds until the highest-priority signal $rtwlt_sta_ssid_1 is connected"'),
        ('#【2】 Internet互联网断线后自动搜寻', '#[2] Scan after the Internet connection drops'),
        ('echo "Internet互联网断线后自动搜寻"', 'echo "Scanning after the Internet connection dropped"'),
    ] + AP_BRACKETS,
    'trunk/user/scripts/sh_ezscript.sh': [AP_CONNECT, AP_BLACKLIST] + [
        ('"10秒后, 自动搜寻 ap"', '"Scanning for an AP in 10 seconds"'),
        ('#搜寻开始/tmp/ap2g5g', '#scan start /tmp/ap2g5g'),
        ('# 【0】从第一行开始（第一行的是最优先信号）；',
         '# [0] start from the first line (the highest-priority signal);'),
        ('# 只执行一次【1】不分顺序自动连接最强信号',
         '# run once [1]: connect to the strongest signal in any order'),
        ('#跳出当前循环', '#skip to the next iteration'),
        ('"当前是黑名单 $rtwlt_sta_ssid, 跳过黑名单继续搜寻"',
         '"$rtwlt_sta_ssid is blacklisted, skipping it and continuing the scan"'),
        ('#强制20MHZ', '#force 20 MHz'),
        ('"$ap 已连接上 $rtwlt_sta_ssid, 成功联网"',
         '"$ap connected to $rtwlt_sta_ssid, Internet available"'),
        ('"$ap 已连接上 $rtwlt_sta_ssid"', '"$ap connected to $rtwlt_sta_ssid"'),
        ('AP不联网列入黑名单:', 'AP has no Internet, blacklisted: '),
    ] + AP_BRACKETS,
    'trunk/user/scripts/autostart.sh': [
        # Marker written only by the Chinese ad-block rules, which this image
        # does not ship; the adbyby line below still runs.
        ("sed -i '/去广告/d' $smartdns_conf\n", ''),
    ],
    'trunk/user/pppoe/detect.sh': [('"开始设置分流"', '"Setting up traffic split"')],
    'trunk/user/shadowsocks/ss/allping.sh': [
        ('"开始ping全部节点,cpu使用率可能会短暂升高..."',
         '"Pinging all nodes; CPU usage may rise briefly..."'),
        ('"已ping完所有节点,延迟和丢包率仅供参考,实际以连接速度为准！"',
         '"All nodes pinged. Latency and loss are indicative only."'),
    ],
    'trunk/user/shadowsocks/ss/dlink.lua': [
        ('-- 分割字符串', '-- split a string'),
        ('-- 这里不是很清楚 有时候结尾带个\\0', '-- the result sometimes ends with \\0'),
        ('-- 过滤掉 \\0', '-- drop \\0'),
        ('-- 处理数据', '-- process data'),
        ('-- 按照官方的建议 默认验证ssl证书', '-- verify the TLS certificate by default, as upstream recommends'),
        ('--vless的传输方式tcp/kcp/ws/http/quic', '--vless transport tcp/kcp/ws/http/quic'),
        ('--vless security默认none', '--vless security defaults to none'),
        ('--传输层security', '--transport layer security'),
        ('--设为level', '--set as level'),
        ('-- 未指定peer（sni）默认使用remote addr', '-- without a peer (SNI), use the remote address'),
        ('-- alias 不参与 hashkey 计算', '-- alias is not part of the hash key'),
        ("log('订阅节点关键字过滤:“' .. v ..'” ，该节点被丢弃')",
         "log('Subscription keyword filter \"' .. v ..'\": node discarded')"),
        ('-- SSD 似乎是这种格式 ssd:// 开头的', '-- SSD links start with ssd://'),
        ('-- SS里面包着 干脆直接这样', '-- SS wrapped inside; handle it directly'),
        ('-- SS SIP008 直接使用 Json 格式', '-- SS SIP008 uses JSON directly'),
        ('-- ssd 外的格式', '-- formats other than ssd'),
        ("log('跳过未知类型: ' .. szType)", "log('Skipping unknown type: ' .. szType)"),
        ('-- 中文做地址的 也没有人拿中文域名搞，就算中文域也有Puny Code SB 机场',
         '-- reject non-ASCII server addresses; IDN domains use Punycode'),
        ("log('丢弃无效节点: ' .. result.type ..' 节点, ' .. result.alias)",
         "log('Discarding invalid node: ' .. result.type ..' node, ' .. result.alias)"),
        ("log('成功解析: ' .. result.type ..' 节点, ' .. result.alias)",
         "log('Parsed: ' .. result.type ..' node, ' .. result.alias)"),
        ("log('成功解析节点数量: ' ..#nodes)", "log('Parsed nodes: ' ..#nodes)"),
        ("log(url .. ': 获取内容为空')", "log(url .. ': empty response')"),
        ('log("更新失败，没有可用的节点信息")', 'log("Update failed: no usable node information")'),
        ('-- 没有 hash 的不参与删除', '-- nodes without a hash are never deleted'),
        ('-- 标记一下', '-- mark it'),
        ("log('忽略手动添加的节点: ' .. old.alias)", "log('Ignoring manually added node: ' .. old.alias)"),
        ("log('新增节点数量: ' .. add, '删除节点数量: ' .. del)",
         "log('Added nodes: ' .. add, 'Deleted nodes: ' .. del)"),
        ("log('订阅更新成功')", "log('Subscription updated')"),
    ],
    'trunk/user/shadowsocks/ss/gentrojanconfig.lua': [
        ('-- 传入连接', '-- inbound'), ('-- 传出连接', '-- outbound'),
    ],
    'trunk/user/shadowsocks/ss/genv2config.lua': [
        ('-- 传入连接', '-- inbound'), ('-- 开启 socks 代理', '-- enable the SOCKS proxy'),
        ('-- 传出连接', '-- outbound'), ('-- 底层传输配置', '-- transport settings'),
        ('-- 额外传出连接', '-- extra outbound'),
    ],
    'trunk/user/shadowsocks/ss/genxrayconfig.lua': [
        ('-- 传入连接', '-- inbound'), ('-- 开启 socks 代理', '-- enable the SOCKS proxy'),
        ('-- 传出连接', '-- outbound'), ('-- 底层传输配置', '-- transport settings'),
        ('--伪装', '--obfuscation'), ('-- 额外传出连接', '-- extra outbound'),
    ],
    'trunk/user/shadowsocks/ss/ssping.lua': [
        ("'节点(\" .. old.alias .. \") 延迟:\" .. server_ping .. \"ms 丢包:\"",
         "'Node (\" .. old.alias .. \") latency: \" .. server_ping .. \" ms, loss: \""),
    ],
    'trunk/user/shadowsocks/scripts/shadowsocks.sh': [
        ('"启用进程资源限制, CPU: $cpu_limit, 内存: $mem_limit"',
         '"Process resource limits enabled, CPU: $cpu_limit, memory: $mem_limit"'),
        ('"正在添加防火墙规则..."', '"Adding firewall rules..."'),
        ('lancons="全部IP走代理..."', 'lancons="All IPs use the proxy..."'),
        ('lancons="指定IP走代理,请到规则管理页面添加需要走代理的IP！"',
         'lancons="Selected IPs use the proxy; add them on the rule management page."'),
        ('"正在启动 $stype 服务器..."', '"Starting $stype server..."'),
        ('"Shadowsocks/ShadowsocksR $threads 线程启动成功!"',
         '"Shadowsocks/ShadowsocksR started with $threads threads"'),
        ('"科学上网启动成功！"', '"Proxy started"'),
        ('"备用服务器启动成功！"', '"Backup server started"'),
        (' 启动成功！"', ' started"'),
        ('"正在启动 $utype 游戏 UDP 中继服务器..."', '"Starting $utype game UDP relay server..."'),
        ('"启动 dns2tcp：5353 端口..."', '"Starting dns2tcp on port 5353..."'),
        ('"启动 dnsproxy：5353 端口..."', '"Starting dnsproxy on port 5353..."'),
        ('# 将dnsserver (上游国外DNS: 比如 8.8.8.8) 放入ipset:gfwlist，强制走SS_SPEC_WAN_FW代理',
         '# Put dnsserver (upstream foreign DNS, e.g. 8.8.8.8) into ipset:gfwlist so it goes through SS_SPEC_WAN_FW'),
        ('"DNS解析方式不支持该选项: $pdnsd_enable , 建议选择dnsproxy"',
         '"Unsupported DNS resolver option: $pdnsd_enable; choose dnsproxy"'),
        ('"启动chinadns分流，仅国外域名走DNS代理..."',
         '"Starting chinadns split: only foreign domains use the DNS proxy..."'),
        ('"启动chinadns分流，全部域名走DNS代理...本次不使用本地cdn域名文件$local_chnlist_file, 下次你自已可以创建它，文件中每行表示一个域名（不用要子域名）"',
         '"Starting chinadns split: all domains use the DNS proxy. The local CDN domain file $local_chnlist_file is not used now; create it with one domain per line (no subdomains)"'),
        ('# 不论chinadns-ng打开与否，都重启dns_proxy',
         '# Restart dns_proxy whether or not chinadns-ng is enabled,'),
        ('# 原因是针对gfwlist ipset有一个专有的dnsmasq配置表（由ss-rule创建放在/tmp/dnsmasq.dom/gfwlist_list.conf)',
         '# because the gfwlist ipset has its own dnsmasq configuration (created by ss-rules in /tmp/dnsmasq.dom/gfwlist_list.conf)'),
        ('# 需要查询上游dns_proxy在本地5353端口', '# that queries the upstream dns_proxy on local port 5353'),
        ('"开始处理 GFWList..."', '"Processing GFWList..."'),
        ('"广告过滤文件下载失败，可能是地址失效或网络异常等！"',
         '"Ad filter download failed: the address may be invalid or the network unavailable"'),
        ('"广告过滤文件下载成功已启用！"', '"Ad filter downloaded and enabled"'),
        ('= 启动 Socks5代理 =', '= Start SOCKS5 proxy ='),
        ('= 启动 SS =', '= Start SS ='),
        ('"内网IP控制为: $lancons"', '"LAN IP control: $lancons"'),
        ('= 关闭SS =', '= Stop SS ='),
        ('"关闭 socks5 服务端进程..."', '"Stopping the socks5 server..."'),
        ('= 启用备用服务器 =', '= Enable backup server ='),
    ],
    'trunk/user/shadowsocks/scripts/ss-monitor': [
        ('"启动 dns2tcp：5353 端口..."', '"Starting dns2tcp on port 5353..."'),
        ('"启动 dnsproxy：5353 端口..."', '"Starting dnsproxy on port 5353..."'),
        ('"DNS解析方式不支持该选项: $pdnsd_enable , 建议选择dnsproxy"',
         '"Unsupported DNS resolver option: $pdnsd_enable; choose dnsproxy"'),
        ('#TODO 这个监控还可以优化！', '#TODO this monitor can be improved'),
        ('#死循环', '#infinite loop'),
        ('"检测到 SS 进程挂掉，正在重启..."', '"SS process died, restarting..."'),
        ('#如果进程挂掉就重启它', '#restart the process if it died'),
        ('"检测到 $bin 进程挂掉，正在重启..."', '"$bin process died, restarting..."'),
        ('"启动chinadns分流，仅国外域名走DNS代理..."',
         '"Starting chinadns split: only foreign domains use the DNS proxy..."'),
        ('"启动chinadns分流，全部域名走DNS代理...本次不使用本地cdn域名文件$local_chnlist_file, 下次你自已可以创建它，文件中每行表示一个域名（不用要子域名）"',
         '"Starting chinadns split: all domains use the DNS proxy. The local CDN domain file $local_chnlist_file is not used now; create it with one domain per line (no subdomains)"'),
    ],
    'trunk/user/shadowsocks/scripts/ss-rules': [
        ('# 运行在router模式下也创建ipset:gfwlist', '# Create ipset:gfwlist in router mode too,'),
        ('# 目的是将dnsmasq.dom/gfwlist_list.conf中查询出的ip加入，应用到iptables规则中',
         '# so that IPs resolved via dnsmasq.dom/gfwlist_list.conf reach the iptables rules'),
        ('# gfwlist ipset几乎没有，必须加！[simonchen]', '# required: the gfwlist ipset is nearly empty [simonchen]'),
        ('# 下面是自定义ip规则白名单和黑名单', '# Custom IP allow and deny lists below'),
        ('"找不到TPROXY模块,UDP模式无法启用"', '"TPROXY module not found; UDP mode cannot be enabled"'),
    ],
    'trunk/user/shadowsocks/scripts/update_dlink.sh': [
        ('"开始运行订阅脚本...请稍后..."', '"Running the subscription script, please wait..."'),
        ('"关闭 ShadowSocksR Plus+..."', '"Stopping ShadowSocksR Plus+..."'),
        ('"正在删除订阅节点..."', '"Deleting subscribed nodes..."'),
        ('"已重置订阅节点文件,请手动刷新页面..."', '"Subscribed node file reset; refresh the page..."'),
        ('"开始更新订阅脚本..."', '"Updating subscriptions..."'),
    ],
    'trunk/user/shadowsocks/scripts/update_gfwlist.sh': [
        ('"GFWList 开始更新..."', '"GFWList update started..."'),
        ('"GFWList 更新完成！"', '"GFWList update finished"'),
        ('"正在重启 ShadowSocksR Plus..."', '"Restarting ShadowSocksR Plus..."'),
        ('"GFWList 下载失败,请重试！"', '"GFWList download failed, try again"'),
    ],
    'trunk/user/chnroute/scripts/update_chnroute.sh': [
        ('"CHNRoute 开始更新..."', '"CHNRoute update started..."'),
        ('"CHNRoute 更新完成！"', '"CHNRoute update finished"'),
    ],
    'trunk/user/wireguard/wireguard.sh': [
        ('"正在启动wireguard"', '"Starting WireGuard"'),
        ('"正在关闭wireguard"', '"Stopping WireGuard"'),
    ],
    'trunk/user/zerotier/zerotier.sh': [
        ('"设备密匙为空,正在生成密匙,请稍后..."', '"Device key is empty, generating a key, please wait..."'),
        ('"找到密匙,正在写入文件,请稍后..."', '"Key found, writing it to a file, please wait..."'),
        ('"找到planet,正在写入文件,请稍后..."', '"Planet found, writing it to a file, please wait..."'),
        ('"自定义planet文件为空,删除..."', '"Custom planet file is empty, removing..."'),
        ('"自定义planet文件不为空,创建..."', '"Custom planet file is not empty, creating..."'),
        ('"正在启动zerotier"', '"Starting ZeroTier"'),
        ('#创建moon节点', '#create a moon node'),
        ('#检查是否合法ip', '#check that the IP is valid'),
        ('"搭建ZeroTier的Moon中转服务器，生成moon配置文件"',
         '"Setting up a ZeroTier moon relay, generating the moon configuration"'),
        ('#自动获取wanip', '#get the WAN IP automatically'),
        ('#不是ip', '#not an IP'),
        ('"生成moon配置文件成功"', '"Moon configuration generated"'),
        ('"生成moon配置文件失败"', '"Moon configuration generation failed"'),
        ('"生成签名文件"', '"Generating the signed file"'),
        ('"创建moons.d文件夹，并把签名文件移动到文件夹内"', '"Creating moons.d and moving the signed file into it"'),
        ('#服务器加入moon server', '#join the moon server'),
        ('"moon节点创建完成"', '"Moon node created"'),
        ('"identity.public不存在"', '"identity.public does not exist"'),
    ],
    'trunk/user/www/n56u_ribbon_fixed/Advanced_frp.asp': [
        ('<title><#Web_Title#> - 内网穿透</title>', '<title><#Web_Title#> - Frp</title>'),
        ('>Frp - 内网穿透</h2>', '>Frp - NAT traversal</h2>'),
        ('frp 是一个可用于内网穿透的高性能的反向代理应用，支持 tcp, udp 协议，为 http 和 https 应用协议提供了额外的能力，且尝试性支持了点对点穿透。',
         'frp is a high-performance reverse proxy for NAT traversal. It supports TCP and UDP, adds features for HTTP and HTTPS, and has experimental peer-to-peer traversal.'),
        ('>启用frpc</a>', '>Enable frpc</a>'),
        ('>启用frps</a>', '>Enable frps</a>'),
        ('<span>frp脚本-请自行配置脚本里的相关参数</span>',
         '<span>frp script: set the parameters in the script yourself</span>'),
    ],
    'trunk/user/www/n56u_ribbon_fixed/validator.js': [
        ('// 37-> 鍵盤向左鍵', '// 37 -> left arrow key'),
        ('//39 ->鍵盤向右鍵', '//39 -> right arrow key'),
        ('//區分是否為IP', '//check whether the value is an IP address'),
        ('/*首字不能為0*/', '/*the first character cannot be 0*/'),
        ('/* IP格式錯誤*/', '/*invalid IP format*/'),
        ('/*IP格式錯誤*/', '/*invalid IP format*/'),
    ],
    'trunk/user/www/n56u_ribbon_fixed/Shadowsocks.asp': [
        ('value=t + "秒";', 'value=t + "s";'),
        ('//节点订阅', '//node subscription'),
        ('//删除全部节点', '//delete all nodes'),
        ('// 分页显示记录数', '// records per page'),
        ('//显示节点下拉列表 by 花妆男', '//node drop-down lists'),
        ('// 渲染父节点  obj 需要渲染的数据 keyStr key需要去除的字符串',
         '// render parent nodes: obj is the data, keyStr is the prefix to strip from keys'),
        ('// 获取TCP节点', '// TCP nodes'),
        ('// 获取UDP节点', '// UDP nodes'),
        ('// 获取SOCK5节点', '// SOCKS5 nodes'),
        ('// 清除TCP旧节点，准备获取新列表信息', '// clear old TCP nodes before loading the new list'),
        ('// 清除UDP旧节点，准备获取新列表信息', '// clear old UDP nodes before loading the new list'),
        ('// 清除SOCK5旧节点，准备获取新列表信息', '// clear old SOCKS5 nodes before loading the new list'),
        ('// 遍历对象', '// iterate over the object'),
        ('// 字符串转为对象', '// parse the string into an object'),
        ('//过滤ping不通的节点', '//skip nodes that do not answer ping'),
        ('// 判断下怕获取失败 ，括号是运算的问题', '// fall back when a field is missing'),
        ('// 添加', '// add'),
        ('// 通过 replacce把不要的字符去掉', '// strip the key prefix'),
        ('//udp列表', '//UDP list'),
        ('//s5列表', '//SOCKS5 list'),
        ('//主服务器列表默认', '//main server list default'),
        ('//UDP服务器列表默认', '//UDP server list default'),
        ('//订阅节点表格', '//subscribed node table'),
        ('//编辑节点', '//edit node'),
        ('//单项删除', '//delete one node'),
        ('//删除选中节点', '//delete selected nodes'),
        ('//ping选中节点', '//ping selected nodes'),
        ('//ping全部节点', '//ping all nodes'),
        ('//td宽度以及内容超过宽度隐藏', '//td width; hide overflowing content'),
        ('//-----------导入链接开始', '//-----------link import start'),
        ('//-----------导入链接结束', '//-----------link import end'),
        ('//点击保存节点按钮', '//save node button'),
        ('//post数据到后台处理', '//post the data to the backend'),
        ('<#running_status#>：</th>', '<#running_status#>:</th>'),
        ('<!--节点列表-->', '<!--node list-->'),
        ('<!--SS参数结束--SSR参数开始-->', '<!--SS parameters end, SSR parameters start-->'),
        ('<!--SSR参数结束-->', '<!--SSR parameters end-->'),
    ],
    # Keep the JavaScript whitespace class identical: escape U+3000.
    'trunk/user/www/n56u_ribbon_fixed/bootstrap/js/bootstrap-table.min.js': [('　', '\\u3000')],
}
# Checked in the image rather than here: only this default value reaches
# libshared.so, and EN.dict is assembled from EN.footer after other localizers.
SOURCE_ONLY = {
    'trunk/user/www/dict/EN.footer': [
        ('load balancing（Avoid affecting web browsing, which may affect speed testing）',
         'load balancing (Avoid affecting web browsing, which may affect speed testing)'),
    ],
    'trunk/user/shared/defaults.c': [
        ('{ "ss_keyword", "过期时间/剩余流量" },', '{ "ss_keyword", "Expire/Remaining" },'),
    ],
}
REMOVE = ['trunk/user/www/n56u_ribbon_fixed/bootstrap/js/bootstrap-table-zh-CN.min.js']
# Generic stop messages: log "关闭 <name> 进程..." -> log "Stopping <name>..."
STOP = re.compile(r'"关闭 ([A-Za-z0-9_.-]+) 进程\.\.\."')


def fail(message):
    raise SystemExit(message)


def apply(root):
    for relative, edits in list(EDITS.items()) + list(SOURCE_ONLY.items()):
        path = root / relative
        if not path.is_file():
            fail('Missing Chinese-text source: ' + relative)
        # Bytes in and out: keep CRLF files byte-identical outside the edits.
        text = path.read_bytes().decode('utf-8')
        for old, new in edits:
            if old not in text and (old, new) not in AP_BRACKETS:
                fail('Chinese-text anchor changed in %s: %r' % (relative, old[:60]))
            text = text.replace(old, new)
        if relative.endswith('shadowsocks.sh'):
            text, count = STOP.subn(r'"Stopping \1..."', text)
            if not count:
                fail('Chinese-text stop messages changed in ' + relative)
        if relative in EDITS:
            for number, line in enumerate(text.splitlines(), 1):
                if CJK.search(line):
                    fail('Chinese text remains in %s:%d: %s' % (relative, number, line.strip()[:120]))
        path.write_bytes(text.encode('utf-8'))
    for relative in REMOVE:
        path = root / relative
        if not path.is_file():
            fail('Missing zh-CN locale: ' + relative)
        path.unlink()
    print('Chinese text replaced in %d files; %d removed' % (len(EDITS) + len(SOURCE_ONLY), len(REMOVE)))


def scan(romfs):
    hits = []
    for path in sorted(romfs.rglob('*')):
        if path.is_symlink() or not path.is_file() or path.name.endswith(SKIP_SUFFIXES):
            continue
        data = path.read_bytes()
        text = None
        if b'\0' not in data[:8192]:
            try:
                text = data.decode('utf-8')
            except UnicodeDecodeError:
                text = None
        name = str(path.relative_to(romfs))
        if text is not None:
            for number, line in enumerate(text.splitlines(), 1):
                if CJK.search(line):
                    hits.append('%s:%d: %s' % (name, number, line.strip()[:120]))
            continue
        for chunk in re.split(rb'[\x00\n\r]', data):
            if len(chunk) < 4:
                continue
            try:
                value = chunk.decode('utf-8')
            except UnicodeDecodeError:
                continue
            if IDEOGRAPHS.search(value) and all(c.isprintable() or c == '\t' for c in value):
                hits.append('%s: %s' % (name, value.strip()[:120]))
    return hits


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--verify-image', action='store_true')
    args = parser.parse_args()
    if not args.verify_image:
        apply(args.source)
        return
    romfs = args.source / 'trunk/romfs'
    if not romfs.is_dir():
        fail('Missing ROMFS: ' + str(romfs))
    hits = scan(romfs)
    if hits:
        print('\n'.join(hits[:80]), file=sys.stderr)
        fail('Chinese text remains in the image: %d strings' % len(hits))
    if (romfs / 'www/bootstrap/js/bootstrap-table-zh-CN.min.js').exists():
        fail('zh-CN table locale remains in the image')
    print('PASS no Chinese text in ROMFS')


if __name__ == '__main__':
    main()
