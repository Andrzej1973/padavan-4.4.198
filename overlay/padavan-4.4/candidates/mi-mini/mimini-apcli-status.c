#include <stdio.h>
#include <sys/socket.h>
#include <unistd.h>
#include "mimini-apcli-observer.h"

int main(int argc, char **argv)
{
    enum mimini_band requested, associated;
    int fd;

    if (argc != 3 || (strcmp(argv[1], "2.4") && strcmp(argv[1], "5")) ||
        !argv[2][0] || strlen(argv[2]) >= IFNAMSIZ) {
        fprintf(stderr, "usage: %s <2.4|5> <apcli-interface>\n", argv[0]);
        return 2;
    }
    requested = !strcmp(argv[1], "2.4") ? MIMINI_2G : MIMINI_5G;
    fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) {
        perror("socket");
        return 2;
    }
    associated = mimini_apcli_associated_band(fd, argv[2], requested);
    close(fd);
    if (associated == MIMINI_NO_BAND) {
        puts("association=unconfirmed");
        return 1;
    }
    printf("association=confirmed uplink_ghz=%s\n", argv[1]);
    return 0;
}
