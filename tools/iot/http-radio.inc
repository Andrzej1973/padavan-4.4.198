/* Classic IoT page, new name/password (#1695 follow-up): the driver opens ra2
 * only with the name and key loaded at 2.4 GHz start. After the page stores
 * them in RAM it asks for the same 2.4 GHz restart the Wireless pages use;
 * RC composes OFF + saved ON, so the RAM profile applies. Same session, POST
 * and CSRF checks as wr_iot_view.cgi. Composed after http-handler.inc. */
static void wr_iot_http_radio_restart_output(const char *url,FILE *stream)
{
 size_t length=wr_iot_http_length;int allowed;
 (void)url;wr_iot_http_length=0;
 allowed=wr_iot_http_view_request_read(get_login_safe(),wr_iot_http_is_post()?"POST":"GET",
  wr_iot_http_content_type(),wr_iot_http_csrf,wr_iot_http_body,length);
 wr_iot_saved_wipe(wr_iot_http_body,sizeof(wr_iot_http_body));
 if(!allowed){websWrite(stream,"{\"error\":\"invalid_request\"}");return;}
 if(nvram_get_int("rt_radio_x")!=1){websWrite(stream,"{\"error\":\"radio_off\"}");return;}
 notify_rc(RCN_RESTART_WIFI2);
 websWrite(stream,"{\"accepted\":true}");
}
static int wr_iot_http_iface_up(const char *name)
{
 char path[64];FILE *f;unsigned int flags=0;
 snprintf(path,sizeof(path),"/sys/class/net/%s/flags",name);
 f=fopen(path,"r");if(!f)return 0;
 if(fscanf(f,"%x",&flags)!=1)flags=0;
 fclose(f);return (flags&1)!=0;
}
/* Read-only progress for the page: 2.4 GHz Main up, IoT carrying traffic. */
static void wr_iot_http_radio_state_output(const char *url,FILE *stream)
{
 FILE *carrier;int iot=0;
 (void)url;
 if(!get_login_safe()){websWrite(stream,"{\"error\":\"unsafe_request\"}");return;}
 if(nvram_get_int("wr_iot_profile_t")==1&&nvram_get_int("wr_iot_network_t")==1&&
    nvram_get_int("wr_iot_firewall_t")==1&&access("/sys/class/net/br-iot/brif/ra2",F_OK)==0){
  carrier=fopen("/sys/class/net/ra2/carrier","r");
  if(carrier){iot=fgetc(carrier)=='1';fclose(carrier);}
 }
 websWrite(stream,"{\"main\":%s,\"iot\":%s}",wr_iot_http_iface_up("ra0")?"true":"false",iot?"true":"false");
}
