/* Read the effective DNS port from bounded regular config files.
 * Directory ordering and suffix filters follow the pinned dnsmasq 2.93 implementation. */
#ifndef WR_IOT_DNS_CONFIG_H
#define WR_IOT_DNS_CONFIG_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <dirent.h>
#include <errno.h>
#include <arpa/inet.h>
/* Padavan shutils.h defines isblank before this header is included.
 * Loading ctype.h here expands that macro inside uClibc declarations.
 * Config grammar uses ASCII whitespace and decimal digits, independent of locale. */
static inline int wr_iot_dns_space(unsigned char c){return c==' '||(c>=9&&c<=13);}
static inline int wr_iot_dns_digit(unsigned char c){return c>='0'&&c<='9';}
struct wr_iot_dns_config_budget {unsigned int files;size_t bytes;int dhcp4;unsigned int dhcp_server;int owned_iot;
 /* interface= names other than lo, as dnsmasq whichdevice() sees them. */
 unsigned int interfaces;int interface_wildcard;char interface[16];};
static inline char *wr_iot_dns_trim(char *value){
 char *end;while(*value==' ')value++;
 end=value+strlen(value);while(end>value&&end[-1]==' ')*--end=0;
 return value;
}
/* Match the pinned dnsmasq quote grammar; hide delimiters until option parsing. */
static const char wr_iot_dns_meta[]="\000123456 \b\t\n78\r90abcdefABCDE\033F:,.";
static inline char wr_iot_dns_hide(char c){unsigned int i;for(i=0;i<sizeof(wr_iot_dns_meta)-1;i++)if(c==wr_iot_dns_meta[i])return (char)i;return c;}
static inline void wr_iot_dns_unhide(char *p){for(;*p;p++)if((unsigned char)*p<sizeof(wr_iot_dns_meta)-1)*p=wr_iot_dns_meta[(unsigned char)*p];}
/* Conservative ownership marker check after quote decoding. Preserve the
 * parser's hidden delimiters in the original value for include processing. */
static inline int wr_iot_dns_config_owned(const char *value){
 char decoded[512];size_t n=strlen(value);
 if(n>=sizeof(decoded))return 1;
 memcpy(decoded,value,n+1);wr_iot_dns_unhide(decoded);
 return strstr(decoded,"br-iot")!=NULL||strstr(decoded,"wr-iot")!=NULL;
}
static inline int wr_iot_dns_config_comments(char *line){
 char *p;int white=1;
 for(p=line;*p;p++){
  if(*p=='"'){
   memmove(p,p+1,strlen(p+1)+1);
   for(;*p&&*p!='"';p++){
    if(*p=='\\'&&p[1]&&strchr("\"tnebr\\",p[1])){
     switch(p[1]){case 't':p[1]='\t';break;case 'n':p[1]='\n';break;case 'b':p[1]='\b';break;case 'r':p[1]='\r';break;case 'e':p[1]='\033';break;}
     memmove(p,p+1,strlen(p+1)+1);
    }
    *p=wr_iot_dns_hide(*p);
   }
   if(!*p)return 0;
   memmove(p,p+1,strlen(p+1)+1);
   if(!*p)break;
  }
  if(wr_iot_dns_space((unsigned char)*p)){*p=' ';white=1;}
  else {if(white&&*p=='#'){*p=0;break;}white=0;}
 }
 return 1;
}
/* IPv4 ranges create the DHCPv4 handler; tags precede the first address.
 * IPv6 ranges alone must not require a DHCPv4 ACK. */
static inline int wr_iot_dns_config_dhcp4(char *value){
 char *token,*save=NULL;struct in_addr address;
 for(token=strtok_r(value,",",&save);token;token=strtok_r(NULL,",",&save)){
  wr_iot_dns_unhide(token);
  if(!strncmp(token,"set:",4)||!strncmp(token,"tag:",4)||!strncmp(token,"net:",4))continue;
  /* dnsmasq also accepts a legacy unprefixed tag before the address. */
  if(strspn(token," .:abcdefABCDEF0123456789")!=strlen(token))continue;
  return inet_pton(AF_INET,token,&address)==1;
 }
 return 0;
}
static inline int wr_iot_dns_config_dhcp_ports(char *value,unsigned int *server){
 char *comma=strchr(value,','),*end;unsigned long first,second;
 if(comma)*comma++=0;
 wr_iot_dns_unhide(value);if(comma)wr_iot_dns_unhide(comma);
 if(!*value)return 0;
 for(end=value;*end;end++)if(!wr_iot_dns_digit((unsigned char)*end))return 0;
 first=strtoul(value,&end,10);if(*end||first>65535)return 0;
 if(comma){
  if(!*comma)return 0;
  for(end=comma;*end;end++)if(!wr_iot_dns_digit((unsigned char)*end))return 0;
  second=strtoul(comma,&end,10);if(*end||second>65535)return 0;
 }
 *server=(unsigned int)first;return 1;
}
/* Count distinct interface= names. A wildcard, like an unknown name in
 * dnsmasq, means more interfaces may arrive, so no single DHCP binding.
 * A name this reader cannot hold is treated the same way: it never fails
 * the read, it only keeps the loopback DHCP probe required. */
static inline void wr_iot_dns_config_interfaces(char *value,struct wr_iot_dns_config_budget *budget){
 char *token,*save=NULL;size_t n;
 for(token=strtok_r(value,",",&save);token;token=strtok_r(NULL,",",&save)){
  wr_iot_dns_unhide(token);token=wr_iot_dns_trim(token);
  n=strlen(token);
  if(!n||n>=sizeof(budget->interface)||strchr(token,'*')){budget->interface_wildcard=1;continue;}
  if(!strcmp(token,"lo"))continue;
  if(budget->interfaces&&!strcmp(budget->interface,token))continue;
  if(!budget->interfaces)memcpy(budget->interface,token,n+1);
  budget->interfaces++;
 }
}
static inline int wr_iot_dns_config_read(const char *,unsigned int,struct wr_iot_dns_config_budget *,unsigned int *);
static inline int wr_iot_dns_config_dir(char *spec,unsigned int depth,struct wr_iot_dns_config_budget *budget,unsigned int *port){
 char *filters[8],*save=NULL,*directory,*token;char paths[8][512],temp[512];
 unsigned int nf=0,count=0,entries=0,i,j;int fd,ok=1;DIR *dir;struct dirent *entry;
 directory=strtok_r(spec,",",&save);if(!directory||!*directory)return 0;
 while((token=strtok_r(NULL,",",&save))){if(nf==8)return 0;filters[nf++]=token;}
 wr_iot_dns_unhide(directory);for(i=0;i<nf;i++)wr_iot_dns_unhide(filters[i]);
 fd=open(directory,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return 0;
 dir=fdopendir(fd);if(!dir){close(fd);return 0;}
 errno=0;
 while((entry=readdir(dir))){
  size_t n=strlen(entry->d_name);int matched=0,required=0,ignored=0,written;struct stat st;
  if(++entries>256){ok=0;break;}
  if(!n||entry->d_name[0]=='.'||entry->d_name[n-1]=='~'||(entry->d_name[0]=='#'&&entry->d_name[n-1]=='#'))continue;
  for(i=0;i<nf;i++){
   const char *suffix=filters[i];size_t length;
   if(*suffix=='*'){if(!suffix[1])continue;required=1;suffix++;length=strlen(suffix);if(n>length&&!strcmp(entry->d_name+n-length,suffix))matched=1;}
   else {length=strlen(suffix);if(n>length&&!strcmp(entry->d_name+n-length,suffix))ignored=1;}
  }
  if(ignored||(required&&!matched))continue;
  if(fstatat(dirfd(dir),entry->d_name,&st,AT_SYMLINK_NOFOLLOW)){ok=0;break;}
  if(S_ISLNK(st.st_mode)){ok=0;break;}
  if(!S_ISREG(st.st_mode))continue;
  if(count==8){ok=0;break;}
  written=snprintf(paths[count],sizeof(paths[count]),"%s/%s",directory,entry->d_name);
  if(written<0||(size_t)written>=sizeof(paths[count])){ok=0;break;}
  count++;errno=0;
 }
 if(errno)ok=0;
 if(closedir(dir))ok=0;
 if(!ok)return 0;
 for(i=0;i<count;i++)for(j=i+1;j<count;j++)if(strcmp(paths[i],paths[j])>0){strcpy(temp,paths[i]);strcpy(paths[i],paths[j]);strcpy(paths[j],temp);}
 for(i=0;i<count;i++)if(!wr_iot_dns_config_read(paths[i],depth+1,budget,port))return 0;
 return 1;
}
static inline int wr_iot_dns_config_read(const char *path,unsigned int depth,struct wr_iot_dns_config_budget *budget,unsigned int *port){
 int fd,ok=1;struct stat st;FILE *fp;char line[512];
 if(depth>4||++budget->files>8)return 0;
 fd=open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);if(fd<0)return 0;
 if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<0||st.st_size>262144){close(fd);return 0;}
 fp=fdopen(fd,"r");if(!fp){close(fd);return 0;}
 while(fgets(line,sizeof(line),fp)){
  char *key,*equal,*value,*end;size_t n=strlen(line);unsigned long parsed;
  budget->bytes+=n;if(budget->bytes>262144||(!strchr(line,'\n')&&!feof(fp))){ok=0;break;}
  if(!wr_iot_dns_config_comments(line)){ok=0;break;}key=wr_iot_dns_trim(line);if(!*key)continue;
  equal=strchr(key,'=');if(!equal){if(!strcmp(key,"dhcp-alternate-port")){budget->dhcp_server=1067;continue;}if(!strcmp(key,"conf-dir")||!strcmp(key,"conf-script")||!strcmp(key,"conf-file")||!strcmp(key,"port")){ok=0;break;}continue;}
  *equal=0;key=wr_iot_dns_trim(key);value=wr_iot_dns_trim(equal+1);
  if(wr_iot_dns_config_owned(value))budget->owned_iot=1;
  if(!strcmp(key,"port")){
   wr_iot_dns_unhide(value);
   if(!*value){ok=0;break;}
   for(end=value;*end;end++)if(!wr_iot_dns_digit((unsigned char)*end)){ok=0;break;}
   if(!ok)break;
   parsed=strtoul(value,&end,10);if(*end||parsed>65535){ok=0;break;}*port=(unsigned int)parsed;
  }else if(!strcmp(key,"conf-file")){
   if(!*value)continue;
   wr_iot_dns_unhide(value);
   if(!wr_iot_dns_config_read(value,depth+1,budget,port)){ok=0;break;}
  }else if(!strcmp(key,"conf-dir")){if(!wr_iot_dns_config_dir(value,depth,budget,port)){ok=0;break;}}
  else if(!strcmp(key,"conf-script")){ok=0;break;}
  else if(!strcmp(key,"dhcp-alternate-port")){if(!wr_iot_dns_config_dhcp_ports(value,&budget->dhcp_server)){ok=0;break;}}
  else if(!strcmp(key,"dhcp-range")){if(wr_iot_dns_config_dhcp4(value))budget->dhcp4=1;}
  else if(!strcmp(key,"interface"))wr_iot_dns_config_interfaces(value,budget);
 }
 if(ferror(fp))ok=0;
 if(fclose(fp))ok=0;
 return ok;
}
static inline int wr_iot_dns_config_services_at(const char *path,unsigned int *out,int *dhcp4,unsigned int *dhcp_server){
 struct wr_iot_dns_config_budget budget={.dhcp_server=67};unsigned int port=53;
 if(!path||!out||!wr_iot_dns_config_read(path,0,&budget,&port))return 0;
 *out=port;if(dhcp4)*dhcp4=budget.dhcp4;if(dhcp_server)*dhcp_server=budget.dhcp_server;return 1;
}
static inline int wr_iot_dns_config_services(const char *path,unsigned int *out,int *dhcp4){
 return wr_iot_dns_config_services_at(path,out,dhcp4,NULL);
}
static inline int wr_iot_dns_config_port(const char *path,unsigned int *out){
 return wr_iot_dns_config_services(path,out,NULL);
}
/* dnsmasq whichdevice()/bind_dhcp_devices(): with interface= naming exactly
 * one interface, the DHCPv4 socket is SO_BINDTODEVICE'd to it. A DHCPINFORM
 * sent over loopback then never reaches the handler (#1686 OFF: br0 only).
 * Counting is approximate: a second name equal to an earlier non-first name
 * is counted twice, which only keeps the loopback probe required. */
static inline int wr_iot_dns_config_dhcp_single_interface(const char *path){
 struct wr_iot_dns_config_budget budget={.dhcp_server=67};unsigned int port=53;
 return path&&wr_iot_dns_config_read(path,0,&budget,&port)&&budget.dhcp4&&
  budget.interfaces==1&&!budget.interface_wildcard;
}
/* Proves absence of the generated IoT markers across the bounded include
 * graph, not absence of arbitrary custom DHCP rules or daemon runtime state. */
static inline int wr_iot_dns_config_without_owned_iot(const char *path){
 struct wr_iot_dns_config_budget budget={.dhcp_server=67};unsigned int port=53;
 return path&&wr_iot_dns_config_read(path,0,&budget,&port)&&!budget.owned_iot;
}
#endif
