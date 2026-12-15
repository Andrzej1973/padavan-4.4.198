#!/usr/bin/env python3
"""Exercise the installed firewall helper; kernel observations are injected."""
import argparse
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
s = (a.source / 'trunk/user/rc/firewall_ex.c').read_text()
start = s.index('static int wr_iot_active_filter_plan(')
opening = s.index('{', start)
depth, end = 1, opening + 1
while depth:
    depth += (s[end] == '{') - (s[end] == '}')
    end += 1
body = s[start:end]
start = s.index('static int wr_iot_firewall_quarantine(')
opening = s.index('{', start)
depth, end = 1, opening + 1
while depth:
    depth += (s[end] == '{') - (s[end] == '}')
    end += 1
body += '\n' + s[start:end]
start = s.index('static int wr_iot_nat_policy(')
opening = s.index('{', start)
depth, end = 1, opening + 1
while depth:
    depth += (s[end] == '{') - (s[end] == '}')
    end += 1
body += '\n' + s[start:end]
anchor='int wr_iot_quarantine_apply(void)\n{'
if s.count(anchor)!=1:raise SystemExit('Installed quarantine apply missing or duplicated')
start=s.index(anchor);opening=s.index('{',start);depth=1;end=opening+1
while depth:
    depth+=(s[end]=='{')-(s[end]=='}');end+=1
body+='\n'+s[start:end]
anchor='int wr_iot_active_filter_apply(const char *lan,const char *wan)\n{'
if s.count(anchor)!=1:raise SystemExit('Installed active filter apply missing or duplicated')
start=s.index(anchor);opening=s.index('{',start);depth=1;end=opening+1
while depth:
    depth+=(s[end]=='{')-(s[end]=='}');end+=1
active_apply=s[start:end]
for anchor in ('int wr_iot_quarantine_reapply(void)\n{',
               'static int wr_iot_policy_current_wan(char out[16])\n{',
               'int wr_iot_active_filter_ready_current(void)\n{',
               'int wr_iot_active_filter_apply_current(void)\n{',
               'int wr_iot_policy_enable_current(void)\n{',
               'static int wr_iot_active_filter_observed(const char *lan,const char *wan)\n{',
               'int wr_iot_active_filter_observed_current(void)\n{'):
    if s.count(anchor)!=1:raise SystemExit('Installed WAN policy adapter missing or duplicated')
    start=s.index(anchor);opening=s.index('{',start);depth=1;end=opening+1
    while depth:
        depth+=(s[end]=='{')-(s[end]=='}');end+=1
    active_apply+='\n'+s[start:end]
anchor='int wr_iot_active_filter_ready(const char *lan,const char *wan)\n{'
if s.count(anchor)!=1:raise SystemExit('Installed active filter readiness missing or duplicated')
start=s.index(anchor);opening=s.index('{',start);depth=1;end=opening+1
while depth:
    depth+=(s[end]=='{')-(s[end]=='}');end+=1
body+='\n'+s[start:end]
prefix = r'''
#define _GNU_SOURCE
#define USE_IPV6 1
#include <syslog.h>
#include "firewall.h"
#include "policy-check.h"
#include "route-snapshot.h"
#include "dns-config.h"
#include <assert.h>
static int owned=1,gate=1,network=1,ap,inventory_ok=1,route_ok=1,overlap;
static int dns_ok=1,dhcp4=1;static unsigned int dns_port=53,dhcp_port=67,index_value=3;
static const char *gateway="192.168.50.1";
static int wr_iot_bridge_is_owned(void){return owned;}
static int get_ap_mode(void){return ap;}
static int nvram_get_int(const char *key){if(!strcmp(key,"wr_iot_firewall_t"))return gate;assert(!strcmp(key,"wr_iot_network_t"));return network;}
static int apply_allowed=1,apply_ready=1,apply_calls,apply_changed,apply_invalid,active_changed;
static int nvram_match(const char *key,const char *value){assert(!strcmp(value,"0")||!strcmp(value,"1"));return !apply_invalid&&nvram_get_int(key)==atoi(value);}
static int policy_ready=1,policy_calls;
static int services_ready=1,set_failed,address_ready=1,address_calls,address_drift;
static int wr_iot_bridge_address_matches(const char *g,const char *m){
 assert(!strcmp(g,gateway)&&!strcmp(m,"255.255.255.0"));
 address_calls++;return address_ready&&!(address_drift&&address_calls==2);
}
static int nvram_set_int_temp(const char *key,int value){assert(!strcmp(key,"wr_iot_firewall_t"));gate=value;return set_failed;}
static int wr_iot_network_services_ready(const char *g){assert(!strcmp(g,gateway));return services_ready;}
static const char *current_wan="eth2.2";static int change_wan,ready_change_wan;
static int observed_ready=1,observed_calls,observed_drift;
static const char *range_end="192.168.50.200";
static int wr_iot_policy_rules_observed(const char *v4,const char *v6){
 assert(strstr(v4,"--dport 53 -j ACCEPT")&&strstr(v6,"-A INPUT -i br-iot -j DROP"));
 observed_calls++;if(change_wan)current_wan="eth2.3";
 if(observed_drift==1)gate=0;
 if(observed_drift==2)network=0;
 if(observed_drift==3)range_end="192.168.50.199";
 return observed_ready;
}
static char *get_wan_unit_value(int unit,const char *key){assert(unit==0&&!strcmp(key,"ifname_t"));return (char *)current_wan;}
static void get_wan_ifname(char out[16]){strcpy(out,"eth2.2");}
static int wr_iot_policy_rules_ready(const char *v4,const char *v6){
 assert(strstr(v4,"--dport 53 -j ACCEPT")&&strstr(v4,"-o eth2.2"));
 assert(strstr(v6,"-A INPUT -i br-iot -j DROP"));policy_calls++;if(ready_change_wan)current_wan="eth2.3";return policy_ready;
}
static int wr_iot_quarantine_can_apply(void){return apply_allowed;}
static int reapply_allowed=1;
static int wr_iot_quarantine_can_reapply(void){return reapply_allowed;}
static int wr_iot_policy_can_apply(void){return apply_allowed;}
static void start_firewall_ex(void){apply_calls++;if(apply_changed)gate=1;if(active_changed)gate=0;if(change_wan)current_wan="eth2.3";}
static int wr_iot_quarantine_ready(void){assert(apply_calls);return apply_ready;}
static const char *nvram_safe_get(const char *key){
 if(!strcmp(key,"wr_iot_gateway_t"))return gateway;
 if(!strcmp(key,"wr_iot_mask_t"))return "255.255.255.0";
 if(!strcmp(key,"wr_iot_start_t"))return "192.168.50.20";
 assert(!strcmp(key,"wr_iot_end_t"));return range_end;
}
static unsigned int fixture_index(const char *name){assert(!strcmp(name,"br-iot"));return index_value;}
static int fixture_services(const char *path,unsigned int *dns,int *dhcp,unsigned int *port){assert(!strcmp(path,"/etc/dnsmasq.conf"));*dns=dns_port;*dhcp=dhcp4;*port=dhcp_port;return dns_ok;}
static int fixture_inventory(struct wr_iot_inventory *out,int ignore){assert(ignore==1);memset(out,0,sizeof(*out));out->ranges[0].first=0xc0a80100;out->ranges[0].last=0xc0a801ff;out->count=1;return inventory_ok;}
static int fixture_routes(struct wr_iot_inventory *out,unsigned int index,uint32_t net,uint32_t mask){assert(index==3&&net==0xc0a83200&&mask==0xffffff00);if(overlap){out->ranges[1].first=net;out->ranges[1].last=net|255;out->count=2;}return route_ok;}
#define IFNAME_BR "br0"
static int wr_iot_network_check(const char *g,const char *mask,const char *first,const char *last){assert(g&&mask&&first&&last);return inventory_ok&&route_ok&&!overlap&&index_value!=0;}
#define if_nametoindex fixture_index
#define wr_iot_dns_config_services_at fixture_services
#define wr_iot_inventory_interfaces fixture_inventory
#define wr_iot_route_snapshot_owned fixture_routes
'''
tail = r'''
static void check(int allow,const char *wan,int expected){
 char text[16384];size_t n;FILE *fp=tmpfile();assert(fp);
 assert(wr_iot_firewall_quarantine(fp,allow,"br0",wan));assert(!fflush(fp));rewind(fp);
 n=fread(text,1,sizeof(text)-1,fp);assert(!ferror(fp));text[n]=0;assert(!fclose(fp));
 if(expected==0){assert(!n);return;}
 if(expected==3){
  assert(strstr(text,"-A INPUT -i ra2 -j DROP"));
  assert(strstr(text,"-A FORWARD -i ra2 -j DROP"));
  assert(strstr(text,"-A FORWARD -o ra2 -j DROP"));
  assert(!strstr(text,"br-iot")&&!strstr(text,"-j ACCEPT"));return;
 }
 assert(strstr(text,"-A INPUT -i br-iot -j DROP"));
 if(expected==1){assert(!strstr(text,"-j ACCEPT"));assert(strstr(text,"-A FORWARD -o ra2 -j DROP"));}
 else {assert(strstr(text,"-A INPUT -i ra2 -j DROP\n-A FORWARD -i ra2 -j DROP\n-A FORWARD -o ra2 -j DROP\n-A INPUT -i br-iot"));assert(strstr(text,"--dport 53 -j ACCEPT"));assert(strstr(text,"--dport 67 -j ACCEPT"));assert(strstr(text,"--dst-range 192.168.1.0-192.168.1.255 -j DROP"));assert(!strstr(text,"--dport 22"));}
}
static void check_active_readback(void){
 struct wr_iot_firewall rules;
 char snapshot[16384];
 char *first_rule;
 int length;
 FILE *fp=tmpfile();
 assert(fp&&wr_iot_active_filter_plan(&rules,"br0","eth2.2"));
 assert(fputs("*filter\n",fp)>=0);
 assert(wr_iot_firewall_quarantine(fp,1,"br0","eth2.2"));
 assert(fputs("COMMIT\n",fp)>=0&&!fflush(fp));
 rewind(fp);
 length=(int)fread(snapshot,1,sizeof(snapshot)-1,fp);
 assert(length>0&&!ferror(fp)&&!fclose(fp));
 snapshot[length]=0;
 assert(wr_iot_policy_snapshot(snapshot,(size_t)length,rules.ipv4));
 first_rule=strchr(snapshot,'\n')+1;
 assert(!strncmp(first_rule,"-A INPUT -i ra2 -j DROP\n",strlen("-A INPUT -i ra2 -j DROP\n")));
 memmove(first_rule,strchr(first_rule,'\n')+1,strlen(strchr(first_rule,'\n')+1)+1);
 assert(!wr_iot_policy_snapshot(snapshot,strlen(snapshot),rules.ipv4));
}
static void check_nat(const char *wan,int expected){
 char text[1024];size_t n;FILE *fp=tmpfile();assert(fp);
 assert(wr_iot_nat_policy(fp,wan));assert(!fflush(fp));rewind(fp);
 n=fread(text,1,sizeof(text)-1,fp);assert(!ferror(fp));text[n]=0;assert(!fclose(fp));
 if(!expected){assert(!n);return;}
 assert(!strcmp(text,"-A POSTROUTING -s 192.168.50.0/255.255.255.0 -o eth2.2 -j MASQUERADE\n"));
}
int main(void){
 check_active_readback();
 apply_allowed=0;assert(wr_iot_active_filter_observed_current());
 assert(observed_calls==1&&!apply_calls&&address_calls==2);
 address_ready=0;assert(!wr_iot_active_filter_observed_current());address_ready=1;
 address_calls=0;address_drift=1;assert(!wr_iot_active_filter_observed_current());
 assert(address_calls==2);address_drift=0;
 observed_drift=1;assert(!wr_iot_active_filter_observed_current());gate=1;
 observed_drift=2;assert(!wr_iot_active_filter_observed_current());network=1;
 observed_drift=3;assert(!wr_iot_active_filter_observed_current());range_end="192.168.50.200";
 observed_drift=0;
 observed_ready=0;assert(!wr_iot_active_filter_observed_current());observed_ready=1;
 services_ready=0;assert(!wr_iot_active_filter_observed_current());services_ready=1;
 gate=0;assert(!wr_iot_active_filter_observed_current());gate=1;
 route_ok=0;assert(!wr_iot_active_filter_observed_current());route_ok=1;
 change_wan=1;assert(!wr_iot_active_filter_observed_current());
 change_wan=0;current_wan="eth2.2";apply_allowed=1;
 int read_only_calls=apply_calls;
 assert(wr_iot_active_filter_ready_current()&&apply_calls==read_only_calls);
 policy_ready=0;assert(!wr_iot_active_filter_ready_current()&&apply_calls==read_only_calls);policy_ready=1;
 ready_change_wan=1;assert(!wr_iot_active_filter_ready_current()&&apply_calls==read_only_calls);
 ready_change_wan=0;current_wan="eth2.2";
 gate=0;services_ready=0;assert(!wr_iot_policy_enable_current());assert(!gate&&!apply_calls);
 services_ready=1;assert(wr_iot_policy_enable_current());assert(gate==1);
 gate=0;policy_ready=0;assert(!wr_iot_policy_enable_current());assert(gate==0);policy_ready=1;
 set_failed=1;assert(!wr_iot_policy_enable_current());assert(gate==0);set_failed=0;
 gate=1;apply_calls=policy_calls=0;
 assert(wr_iot_active_filter_apply_current());
 current_wan="";assert(wr_iot_active_filter_apply_current());
 current_wan="01234567890123456";assert(!wr_iot_active_filter_apply_current());
 current_wan="br0";assert(!wr_iot_active_filter_apply_current());
 current_wan="eth2.2";change_wan=1;assert(!wr_iot_active_filter_apply_current());
 change_wan=0;current_wan="eth2.2";apply_calls=policy_calls=0;
 assert(wr_iot_active_filter_apply("br0","eth2.2"));assert(apply_calls==1);
 apply_allowed=0;assert(!wr_iot_active_filter_apply("br0","eth2.2"));assert(apply_calls==1);apply_allowed=1;
 route_ok=0;assert(!wr_iot_active_filter_apply("br0","eth2.2"));assert(apply_calls==1);route_ok=1;
 policy_ready=0;assert(!wr_iot_active_filter_apply("br0","eth2.2"));assert(apply_calls==2);policy_ready=1;
 active_changed=1;assert(!wr_iot_active_filter_apply("br0","eth2.2"));assert(apply_calls==3&&gate==0);
 active_changed=0;gate=1;apply_calls=policy_calls=0;
 assert(wr_iot_active_filter_ready("br0","eth2.2"));assert(policy_calls==1);
 policy_ready=0;assert(!wr_iot_active_filter_ready("br0","eth2.2"));policy_ready=1;
 gate=0;assert(!wr_iot_active_filter_ready("br0","eth2.2"));gate=1;
 network=0;assert(!wr_iot_active_filter_ready("br0","eth2.2"));network=1;
 apply_invalid=1;assert(!wr_iot_active_filter_ready("br0","eth2.2"));apply_invalid=0;
 route_ok=0;assert(!wr_iot_active_filter_ready("br0","eth2.2"));route_ok=1;
 assert(policy_calls==2);
 check_nat("eth2.2",1);
 owned=0;check_nat("eth2.2",0);owned=1;gate=0;check_nat("eth2.2",0);gate=1;
 network=0;check_nat("eth2.2",0);network=1;ap=1;check_nat("eth2.2",0);ap=0;
 dns_port=5353;check_nat("eth2.2",0);dns_port=53;dhcp_port=1067;check_nat("eth2.2",0);dhcp_port=67;
 dhcp4=0;check_nat("eth2.2",0);dhcp4=1;dns_ok=0;check_nat("eth2.2",0);dns_ok=1;
 inventory_ok=0;check_nat("eth2.2",0);inventory_ok=1;route_ok=0;check_nat("eth2.2",0);route_ok=1;
 overlap=1;check_nat("eth2.2",0);overlap=0;gateway="invalid";check_nat("eth2.2",0);gateway="192.168.50.1";
 check_nat("",0);check_nat("br0",0);check_nat("br-iot",0);check_nat("eth2.2\n-j ACCEPT",0);check_nat("eth2.2",1);
 owned=0;check(1,"eth2.2",3);check(0,"eth2.2",3);
 owned=1;check(0,"eth2.2",1);check(1,"eth2.2",2);
 gate=0;check(1,"eth2.2",1);gate=1;network=0;check(1,"eth2.2",1);network=1;
 ap=1;check(1,"eth2.2",1);ap=0;dns_ok=0;check(1,"eth2.2",1);dns_ok=1;
 dns_port=0;check(1,"eth2.2",1);dns_port=5353;check(1,"eth2.2",1);dns_port=53;
 dhcp4=0;check(1,"eth2.2",1);dhcp4=1;dhcp_port=1067;check(1,"eth2.2",1);dhcp_port=67;
 index_value=0;check(1,"eth2.2",1);index_value=3;inventory_ok=0;check(1,"eth2.2",1);inventory_ok=1;
 route_ok=0;check(1,"eth2.2",1);route_ok=1;overlap=1;check(1,"eth2.2",1);overlap=0;
 gateway="invalid";check(1,"eth2.2",1);gateway="192.168.50.1";check(1,"eth2.2\n-j ACCEPT",1);
 check(1,"",2);check(1,"eth2.2",2);
 gate=network=0;assert(wr_iot_quarantine_apply());assert(apply_calls==1);
 gate=1;assert(!wr_iot_quarantine_apply());assert(apply_calls==1);gate=0;
 network=1;assert(!wr_iot_quarantine_apply());assert(apply_calls==1);network=0;
 apply_allowed=0;assert(!wr_iot_quarantine_apply());assert(apply_calls==1);apply_allowed=1;
 apply_invalid=1;assert(!wr_iot_quarantine_apply());assert(apply_calls==1);apply_invalid=0;
 apply_ready=0;assert(!wr_iot_quarantine_apply());assert(apply_calls==2);apply_ready=1;
 apply_changed=1;assert(!wr_iot_quarantine_apply());assert(apply_calls==3&&gate==1);
 apply_changed=0;gate=0;assert(wr_iot_quarantine_apply());assert(apply_calls==4);
 /* Normal OFF retains an UP bridge: cold apply eligibility may refuse,
  * while the separate current owned/DOWN-BSS reapply eligibility permits. */
 apply_allowed=0;assert(wr_iot_quarantine_reapply());assert(apply_calls==5);
 reapply_allowed=0;assert(!wr_iot_quarantine_reapply());assert(apply_calls==5);
 reapply_allowed=1;gate=1;assert(!wr_iot_quarantine_reapply());assert(apply_calls==5);gate=0;
 apply_allowed=1;
 puts("PASS installed quarantine apply: disabled gates and eligible bridge required, final policy failure and post-script gate change rejected; firewall execution injected");
 puts("PASS installed IoT firewall and scoped NAT helpers: scoped allow, ownership/gates, DNS/DHCP ports, inventory failures and overlap quarantine; kernel observations injected");return 0;
}
'''
a.output.write_text(prefix + body + '\n' + active_apply + '\n' + tail)
