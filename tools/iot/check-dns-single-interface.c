/* Host fixture: detect the dnsmasq configurations in which whichdevice()
 * binds the DHCPv4 socket to one interface, so the loopback DHCPINFORM
 * readiness probe cannot be answered. Config parsing only; no daemon. */
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "dns-config.h"
static char path[]="/tmp/wr-iot-dns-single-XXXXXX";
static int single(const char *text){
 FILE *fp=fopen(path,"w");assert(fp);assert(fputs(text,fp)>=0);assert(!fclose(fp));
 return wr_iot_dns_config_dhcp_single_interface(path);
}
int main(void){
 static const char base[]="user=nobody\nbind-dynamic\ninterface=br0\nlisten-address=192.168.20.1\n"
  "dhcp-range=192.168.20.2,192.168.20.244,255.255.255.0,1d\n";
 char text[1024];unsigned int port;int dhcp4;unsigned int dhcp_port;
 int fd=mkstemp(path);assert(fd>=0);close(fd);
 /* Stock Padavan without IoT: the #1686 OFF target, bound to br0. */
 assert(single(base));
 assert(wr_iot_dns_config_services_at(path,&port,&dhcp4,&dhcp_port)&&port==53&&dhcp4&&dhcp_port==67);
 /* IoT active: br-iot adds a second DHCP interface, socket stays unbound. */
 snprintf(text,sizeof(text),"%sinterface=br-iot\ndhcp-range=set:wr-iot,192.168.40.100,192.168.40.199,255.255.255.0,3600\n",base);
 assert(!single(text));
 assert(!single("interface=br0,br-iot\ndhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 /* lo never counts; a repeated name is one interface. */
 assert(single("interface=lo\ninterface=br0\ninterface=br0\ndhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 /* Wildcards or no interface= keep dnsmasq unbound. */
 assert(!single("interface=br*\ndhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 assert(!single("dhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 /* No DHCPv4 range: nothing to probe, not reported as bound. */
 assert(!single("interface=br0\n"));
 assert(!single("interface=br0\ndhcp-range=::1,::400,constructor:br0\n"));
 /* An empty or unrepresentable name is not assumed bound, and existing
  * readers still accept the file exactly as before. */
 assert(!single("interface=\ndhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 assert(!single("interface=an-interface-name-too-long\ndhcp-range=192.168.20.2,192.168.20.9,1h\n"));
 assert(wr_iot_dns_config_services_at(path,&port,&dhcp4,&dhcp_port)&&dhcp4);
 assert(single(base)&&wr_iot_dns_config_without_owned_iot(path));
 unlink(path);
 puts("PASS dnsmasq single DHCP interface: stock br0 bound, br-iot/list/wildcard/none unbound, lo and duplicates ignored, no DHCPv4 range not bound, unreadable names keep the probe, other readers unchanged");
 return 0;
}
