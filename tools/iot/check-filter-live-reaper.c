/* Host fixture: the firewall readback must survive a PID1-style SIGCHLD
 * reaper (Padavan init.c catch_sig_reap: waitpid(-1, NULL, WNOHANG) in the
 * handler). Before SIGCHLD was held, the reaper usually took the
 * iptables-save child first and a single readback failed with ECHILD. */
#define _GNU_SOURCE
#include <assert.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
static char script[]="/tmp/wr-iot-iptables-save-XXXXXX";
#define WR_IOT_IPTABLES_SAVE script
#define WR_IOT_IP6TABLES_SAVE script
#include "quarantine-live.h"
static volatile sig_atomic_t reaped;
static void reap(int sig){
 int saved=errno;(void)sig;
 while(waitpid(-1,NULL,WNOHANG)>0)reaped++;
 errno=saved;
}
int main(void){
 static const char body[]="#!/bin/sh\n"
  "echo '*filter'\necho '-A INPUT -i br-iot -j DROP'\n"
  "echo '-A FORWARD -i br-iot -j DROP'\necho '-A FORWARD -o br-iot -j DROP'\necho COMMIT\n";
 static const char expected[]="-A INPUT -i br-iot -j DROP\n-A FORWARD -i br-iot -j DROP\n-A FORWARD -o br-iot -j DROP\n";
 struct sigaction action={0};sigset_t mask;int fd,i,passed=0;pid_t other;
 fd=mkstemp(script);assert(fd>=0);
 assert(write(fd,body,sizeof(body)-1)==(ssize_t)(sizeof(body)-1));
 assert(!fchmod(fd,0700)&&!close(fd));
 action.sa_handler=reap;sigemptyset(&action.sa_mask);action.sa_flags=SA_RESTART;
 assert(!sigaction(SIGCHLD,&action,NULL));
 /* One-shot readbacks, as the profile edit path makes them. */
 for(i=0;i<40;i++)passed+=wr_iot_policy_live(i&1,expected);
 printf("readbacks passed %d/40 under a PID1-style reaper\n",passed);
 assert(passed==40);
 /* SIGCHLD is not left blocked, and the reaper still collects others. */
 assert(!sigprocmask(SIG_SETMASK,NULL,&mask)&&!sigismember(&mask,SIGCHLD));
 reaped=0;other=fork();assert(other>=0);if(!other)_exit(0);
 for(i=0;i<200&&!reaped;i++)usleep(5000);
 assert(reaped==1);
 /* A mismatching ruleset is still refused. */
 assert(!wr_iot_policy_live(0,"-A INPUT -i ra2 -j DROP\n-A FORWARD -i ra2 -j DROP\n"));
 unlink(script);
 puts("PASS firewall readback under PID1 SIGCHLD reaper: 40/40 one-shot readbacks, mask restored, other children still reaped, mismatch refused");
 return 0;
}
