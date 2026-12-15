#include "firewall.h"
#include <assert.h>
#include "quarantine-check.h"
#include "policy-normalize.h"
#include "policy-check.h"
int main(void) {
 const char *wg2_web="-A INPUT -s 192.168.31.2/32 -d 192.168.31.1/32 "
                     "-i wg2 -p tcp -m tcp --dport 80 -j ACCEPT\n";
 {
  char a[1024],b[1024];
  assert(wr_iot_policy_normalize(a,sizeof(a),"-A INPUT -i br-iot -d 192.168.50.1 -p udp --dport 53 -j ACCEPT"));
  assert(wr_iot_policy_normalize(b,sizeof(b),"-A INPUT -d 192.168.50.1/32 -i br-iot -p udp -m udp --dport 53 -j ACCEPT"));
  assert(!strcmp(a,b));
  assert(wr_iot_policy_normalize(a,sizeof(a),"-A FORWARD ! -s 192.168.50.0/255.255.255.0 -m state --state NEW,ESTABLISHED,RELATED -j DROP"));
  assert(wr_iot_policy_normalize(b,sizeof(b),"-A FORWARD ! -s 192.168.50.0/24 -m state --state RELATED,NEW,ESTABLISHED -j DROP"));
  assert(!strcmp(a,b));
  assert(wr_iot_policy_normalize(b,sizeof(b),"-A FORWARD -s 192.168.50.0/24 -m state --state RELATED,NEW,ESTABLISHED -j DROP"));
  assert(strcmp(a,b));
  assert(!wr_iot_policy_normalize(b,sizeof(b),"-A INPUT -s 192.168.50.0/255.0.255.0 -j ACCEPT"));
  assert(!wr_iot_policy_normalize(b,sizeof(b),"-A INPUT -m state --state NEW,UNKNOWN -j ACCEPT"));
  assert(!wr_iot_policy_normalize(b,sizeof(b),"-A INPUT -m state --state NEW,NEW -j ACCEPT"));
  assert(!wr_iot_policy_normalize(b,2,"-A INPUT -j DROP"));
  puts("PASS policy normalization: equivalent masks/host addresses/protocol modules/state order, negation preserved, malformed masks/states and bounds rejected");
 }
 struct wr_iot_firewall out,before;struct wr_iot_range lan={0xc0a80100,0xc0a801ff};
 assert(wr_iot_firewall_plan(&out,0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,0));assert(!out.ipv4[0]&&!out.ipv6[0]);
 assert(wr_iot_firewall_plan(&out,1,"br0","eth2.2","192.168.50.1","255.255.255.0","192.168.50.20","192.168.50.200",&lan,1));
 {
  char snapshot[16384],bad[16384],*port;
  snprintf(snapshot,sizeof(snapshot),"*filter\n:INPUT ACCEPT [0:0]\n:FORWARD ACCEPT [0:0]\n%sCOMMIT\n",out.ipv4);
  assert(wr_iot_policy_snapshot(snapshot,strlen(snapshot),out.ipv4));
  snprintf(bad,sizeof(bad),"*filter\n-A INPUT -j ACCEPT\n%sCOMMIT\n",out.ipv4);
  assert(!wr_iot_policy_snapshot(bad,strlen(bad),out.ipv4));
  snprintf(bad,sizeof(bad),"*filter\n%s%sCOMMIT\n",wg2_web,out.ipv4);
  assert(!wr_iot_policy_snapshot(bad,strlen(bad),out.ipv4));
  snprintf(bad,sizeof(bad),"*filter\n%s%sCOMMIT\n",out.ipv4,wg2_web);
  assert(wr_iot_policy_snapshot(bad,strlen(bad),out.ipv4));
  strcpy(bad,snapshot);port=strstr(bad,"--dport 53");assert(port);port[9]='4';
  assert(!wr_iot_policy_snapshot(bad,strlen(bad),out.ipv4));
  assert(!wr_iot_policy_snapshot(snapshot,strlen(snapshot)-8,out.ipv4));
  snprintf(snapshot,sizeof(snapshot),"*filter\n%sCOMMIT\n",out.ipv6);
  assert(wr_iot_policy_snapshot(snapshot,strlen(snapshot),out.ipv6));
  puts("PASS expected active policy prefixes: complete IPv4/IPv6 plan, prior accept and changed DNS port rejected; live capture not bound");
 }
 assert(strstr(out.ipv4,"--dst-range 192.168.1.0-192.168.1.255 -j DROP"));
 assert(strstr(out.ipv4,"-A INPUT -i br-iot -j DROP"));
 assert(strstr(out.ipv4,"-A FORWARD -i br-iot -o eth2.2 -m state --state NEW,ESTABLISHED,RELATED -j ACCEPT"));
 assert(strstr(out.ipv4,"--dst-range")<strstr(out.ipv4,"-o eth2.2"));
 assert(!strstr(out.ipv4,"--dport 22")&&!strstr(out.ipv4,"--dport 80"));
 assert(strstr(out.ipv6,"-A FORWARD -o br-iot -j DROP"));
 assert(wr_iot_firewall_plan(&out,1,"br0","","192.168.50.1","255.255.255.0","192.168.50.20","192.168.50.200",&lan,1));
 assert(!strstr(out.ipv4,"NEW,ESTABLISHED,RELATED -j ACCEPT"));
 memset(&before,0xa5,sizeof(before));out=before;
#define BAD(w,c) do {assert(!wr_iot_firewall_plan(&out,1,"br0",w,"192.168.50.1","255.255.255.0","192.168.50.20","192.168.50.200",&lan,c));assert(!memcmp(&out,&before,sizeof(out)));} while(0)
 BAD("br0",1);BAD("br-iot",1);BAD("eth2.2\n-j ACCEPT",1);BAD("eth2.2",17);
 {
  const char *rules="*filter\n:INPUT ACCEPT [0:0]\n:FORWARD ACCEPT [0:0]\n"
   "-A INPUT -i br-iot -j DROP\n-A FORWARD -i br-iot -j DROP\n"
   "-A FORWARD -o br-iot -j DROP\n-A INPUT -i ra2 -j DROP\n"
   "-A FORWARD -i ra2 -j DROP\n-A FORWARD -o ra2 -j DROP\nCOMMIT\n";
  char bad[1024];size_t length=strlen(rules);
  assert(wr_iot_quarantine_snapshot(rules,length));
  assert(!wr_iot_quarantine_snapshot(rules,length-1));
  snprintf(bad,sizeof(bad),"*filter\n-A INPUT -j ACCEPT\n%s",strchr(rules,'\n')+1);
  assert(!wr_iot_quarantine_snapshot(bad,strlen(bad)));
  snprintf(bad,sizeof(bad),"*filter\n%s%s",wg2_web,strchr(rules,'\n')+1);
  assert(!wr_iot_quarantine_snapshot(bad,strlen(bad)));
  snprintf(bad,sizeof(bad),"%.*s%sCOMMIT\n",(int)(length-strlen("COMMIT\n")),rules,wg2_web);
  assert(wr_iot_quarantine_snapshot(bad,strlen(bad)));
  strcpy(bad,rules);memcpy(strstr(bad,"ra2"),"ra3",3);
  assert(!wr_iot_quarantine_snapshot(bad,strlen(bad)));
  snprintf(bad,sizeof(bad),"%s%s",rules,rules);
  assert(!wr_iot_quarantine_snapshot(bad,strlen(bad)));
  assert(!wr_iot_quarantine_snapshot(NULL,0));
  puts("PASS quarantine snapshot parser: chain prefixes, missing commit, prior accept, wrong interface and duplicate filter rejected; live kernel capture not bound");
 }
 puts("PASS IoT firewall fragment candidate: ordered isolation, scoped DHCP/DNS, WAN-only forwarding, no-WAN drop, IPv6 drop, bounded input; packet behavior unverified");return 0;
}
