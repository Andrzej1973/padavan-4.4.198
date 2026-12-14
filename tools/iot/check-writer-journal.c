#define _GNU_SOURCE
#include "writer-journal.h"
#include <assert.h>
static void put(const char *path,const char *value){FILE *fp=fopen(path,"w");assert(fp);assert(fputs(value,fp)>=0);assert(!fclose(fp));}
int main(void){
 char dir[]="/tmp/iot-writers-XXXXXX";const char *paths[]={"a","b","c","d","e","f","g","h"};
 struct wr_iot_service_transaction t;int token;size_t i;
 assert(mkdtemp(dir));assert(!chdir(dir));wr_iot_service_transaction_init(&t);
 assert(wr_iot_writer_journal_begin(14));assert(wr_iot_writer_journal_end(14));
 assert(!wr_iot_writer_journal_bind(&t));token=wr_iot_service_guard_enter(1);assert(token==1);
 t.lock.fd=wr_iot_service_guard_dup();assert(t.lock.fd>=0);
 for(i=0;i<8;i++){put(paths[i],"old\n");}
 assert(wr_iot_bundle_capture(&t.files,paths,8));t.active=1;
 assert(wr_iot_writer_journal_bind(&t));assert(!wr_iot_writer_journal_bind(&t));
 assert(!wr_iot_writer_journal_failed());{FILE *full=wr_iot_writer_fopen("/dev/full","w");assert(full);(void)fputs("partial",full);assert(wr_iot_writer_fclose(full)==EOF);assert(wr_iot_writer_journal_failed());}
 assert(!wr_iot_writer_fopen("missing-directory/file","w"));assert(wr_iot_writer_journal_failed());
 assert(wr_iot_writer_journal_begin(14));put("b","changed\n");assert(!wr_iot_writer_journal_unbind(&t));
 assert(!wr_iot_writer_journal_begin(6));assert(t.files.pending==14);assert(wr_iot_writer_journal_failed());
 assert(wr_iot_writer_journal_end(14));assert(wr_iot_bundle_restore(&t.files));
 assert(wr_iot_writer_journal_unbind(&t));assert(!wr_iot_writer_journal_failed());assert(wr_iot_service_transaction_finish(&t,"service.lock"));wr_iot_service_guard_leave(token);
 assert(!wr_iot_writer_journal_bound());
 /* #1687 OFF: the gate is already 0, so the legacy in-place rewrite of
  * dnsmasq.conf (index 0) ran outside the journal. Seal and recovery then
  * both refuse; only a journalled write lets the transaction seal. */
 {struct wr_iot_service_transaction u;int unjournalled;
  for(unjournalled=1;unjournalled>=0;unjournalled--){
   for(i=0;i<8;i++){put(paths[i],"old\n");}
   wr_iot_service_transaction_init(&u);token=wr_iot_service_guard_enter(1);assert(token==1);
   u.lock.fd=wr_iot_service_guard_dup();assert(u.lock.fd>=0);
   assert(wr_iot_bundle_capture(&u.files,paths,8));u.active=1;u.files.journalled=1;
   assert(wr_iot_writer_journal_bind(&u));assert(wr_iot_writer_journal_bound());
   if(unjournalled)put("a","without iot\n");
   else {assert(wr_iot_writer_journal_begin(1));put("a","without iot\n");assert(wr_iot_writer_journal_end(1));}
   assert(wr_iot_service_transaction_seal(&u,"service.lock")==!unjournalled);
   if(unjournalled){
    assert(!wr_iot_bundle_restore(&u.files));
    assert(wr_iot_writer_journal_unbind(&u));
    wr_iot_bundle_release(&u.files);wr_iot_service_lock_release(&u.lock);u.active=0;
   }else{
    assert(wr_iot_writer_journal_unbind(&u));assert(wr_iot_service_transaction_finish(&u,"service.lock"));
   }
   assert(!wr_iot_writer_journal_bound());wr_iot_service_guard_leave(token);
  }
 }
 for(i=0;i<8;i++){assert(!unlink(paths[i]));}
 assert(!unlink("service.lock"));assert(!chdir("/tmp"));assert(!rmdir(dir));
 puts("PASS journal binding requires matching held guard; nested overlap refuses without clearing outer intents; confirmed writes recover; binding retains pending state; unjournalled rewrite blocks seal and recovery, journalled rewrite seals (#1687 OFF); controller integration pending");return 0;
}
