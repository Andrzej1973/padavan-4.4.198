/* Task-context key derivation under the existing configuration/lifetime owner.
 * Derivation must run outside spinlocks/atomic/IRQ context. Caller retains a
 * task-owned configuration lease and lifetime pin across work and revalidation.
 * No ioctl, firmware operation or key export. Caller must fence all setters
 * and revalidate its generation/ticket before using this observation. */
#ifndef WR_IOT_PRECREATED_KEY_MATCH_H
#define WR_IOT_PRECREATED_KEY_MATCH_H
#include "precreated-loaded-config.h"
/* WPA2 PMK from a 64-hex key or an 8..63 printable passphrase, as the vendor
 * RtmpPasswordHash derives it. Returns 1 with out[32]; wipes its own copies. */
static inline int wr_iot_precreated_pmk_derive(const unsigned char *ssid,unsigned int ssid_length,
 const char *password,unsigned int password_length,unsigned char *out)
{
 unsigned char derived[40]={0};char passphrase[64];
 volatile unsigned char *wipe;unsigned int i;int result=0;
 if(!ssid||!password||!out||ssid_length<1||ssid_length>32||password_length<8||password_length>64)return 0;
 if(password_length==64){
  for(i=0;i<64;i++){
   unsigned char c=(unsigned char)password[i];unsigned int nibble;
   if(c>='0'&&c<='9')nibble=c-'0';
   else if(c>='a'&&c<='f')nibble=c-'a'+10;
   else if(c>='A'&&c<='F')nibble=c-'A'+10;
   else goto done;
   derived[i/2]=(unsigned char)((derived[i/2]<<4)|nibble);
  }
 }else{
  for(i=0;i<password_length;i++){
   unsigned char c=(unsigned char)password[i];
   if(c<32||c>126)goto done;
   passphrase[i]=password[i];
  }
  passphrase[password_length]=0;
  if(!RtmpPasswordHash(passphrase,(unsigned char *)ssid,(int)ssid_length,derived))goto done;
 }
 for(i=0;i<32;i++)out[i]=derived[i];
 result=1;
 done:
 wipe=derived;for(i=0;i<sizeof(derived);i++)wipe[i]=0;
 wipe=(volatile unsigned char *)passphrase;for(i=0;i<sizeof(passphrase);i++)wipe[i]=0;
 return result;
}
static inline int wr_iot_precreated_key_matches(PRTMP_ADAPTER ad,PNET_DEV dev,
 const unsigned char *ssid,unsigned int ssid_length,const char *password,unsigned int password_length)
{
 unsigned char derived[32]={0};volatile unsigned char *wipe;unsigned int i;int result=0;
 if(!ad||!dev)return 0;
 if(wr_iot_precreated_pmk_derive(ssid,ssid_length,password,password_length,derived))
  result=wr_iot_precreated_loaded_matches(ad,dev,ssid,ssid_length,derived,32);
 wipe=derived;for(i=0;i<sizeof(derived);i++)wipe[i]=0;
 return result;
}
/* New IoT name/password without a 2.4 GHz restart (#1696 follow-up). Only on
 * the third-BSS open path: ra2 is closed and the BSS_OPEN ticket excludes the
 * participating mutators; task context, no transition spinlock held. The
 * loaded BSS must already be the WPA2-PSK/AES third BSS of this device. Store
 * the requested SSID and its PMK the way Set_AP_SSIDSingle_Proc and
 * Set_AP_WPAPSK_Proc store them. On MT7603 (HIF_MT) the beacon and probe
 * responses are built from these fields when sent (APMakeBssBeacon returns
 * early), so ra0/ra1, the AP and the radio keep running. No hardware access.
 * Returns the loaded-config match after the write. */
static inline int wr_iot_precreated_key_apply(PRTMP_ADAPTER ad,PNET_DEV dev,
 const unsigned char *ssid,unsigned int ssid_length,const char *password,unsigned int password_length)
{
 unsigned char derived[32]={0};volatile unsigned char *wipe;unsigned int i;int result=0;
 BSS_STRUCT *bss;
 if(!ad||!dev||!ssid||!password||ssid_length<1||ssid_length>32||
    ssid_length>sizeof(ad->ApCfg.MBSSID[2].Ssid)||
    password_length>=sizeof(ad->ApCfg.MBSSID[2].WPAKeyString)||
    !IS_MT7603(ad)||ad->ApCfg.BssidNum<3||
    ad->ApCfg.BssidNum>sizeof(ad->ApCfg.MBSSID)/sizeof(ad->ApCfg.MBSSID[0]))return 0;
 bss=&ad->ApCfg.MBSSID[2];
 if(bss->wdev.if_dev!=dev||bss->wdev.AuthMode!=Ndis802_11AuthModeWPA2PSK||
    bss->wdev.WepStatus!=Ndis802_11AESEnable||
    bss->wdev.GroupKeyWepStatus!=Ndis802_11AESEnable||bss->wdev.IEEE8021X)return 0;
 if(!wr_iot_precreated_pmk_derive(ssid,ssid_length,password,password_length,derived))goto done;
 for(i=0;i<sizeof(bss->Ssid);i++)bss->Ssid[i]=i<ssid_length?ssid[i]:0;
 bss->SsidLen=(unsigned char)ssid_length;
 for(i=0;i<32;i++)bss->PMK[i]=derived[i];
 for(i=0;i<sizeof(bss->WPAKeyString);i++)bss->WPAKeyString[i]=i<password_length?(unsigned char)password[i]:0;
 result=wr_iot_precreated_loaded_matches(ad,dev,ssid,ssid_length,derived,32);
 done:
 wipe=derived;for(i=0;i<sizeof(derived);i++)wipe[i]=0;
 return result;
}
#endif
