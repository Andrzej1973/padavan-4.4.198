#define _DEFAULT_SOURCE
#include <errno.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#include "driver-api-open-current-wire.h"

int main(int argc, char **argv)
{
    static const char digits[] = "0123456789abcdef";
    struct wr_iot_driver_open_current_result observed;
    struct ifreq request = {0};
    unsigned char nonce[16], wire[64];
    int fd, result, query_errno, close_result, close_errno;

    if (argc != 2 || strlen(argv[1]) != 32 || strspn(argv[1], digits) != 32) {
        fputs("Expected a 32-digit lowercase activation ID\n", stderr);
        return 2;
    }
    for (size_t i = 0; i < sizeof(nonce); ++i) {
        unsigned int high = (unsigned int)(strchr(digits, argv[1][i * 2]) - digits);
        unsigned int low = (unsigned int)(strchr(digits, argv[1][i * 2 + 1]) - digits);
        nonce[i] = (unsigned char)((high << 4) | low);
    }
    if (!wr_iot_driver_open_current_query_encode(wire, sizeof(wire), nonce))
        return 2;
    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) {
        perror("socket");
        return 1;
    }
    memcpy(request.ifr_name, "ra2", sizeof("ra2"));
    request.ifr_data = (char *)wire;
    result = ioctl(fd, WR_IOT_DRIVER_IOCTL_CLOSED_CONFIG, &request);
    query_errno = result == 0 ? 0 : errno;
    close_result = close(fd);
    close_errno = close_result == 0 ? 0 : errno;
    if (result != 0 || close_result != 0) {
        fprintf(stderr, "OPEN_CURRENT ioctl=%d errno=%d close=%d errno=%d\n",
                result, query_errno, close_result, close_errno);
        return 1;
    }
    /* Validate framing and nonce. The returned epoch and generation are
     * observations only. This probe cannot compare against rc private state. */
    if (!wr_iot_driver_open_current_decode(&observed, nonce,
            wr_iot_driver_get64(wire + 24), wr_iot_driver_get64(wire + 32),
            wire, sizeof(wire))) {
        fputs("Invalid OPEN_CURRENT response\n", stderr);
        return 1;
    }
    printf("OPEN_CURRENT epoch=%llu generation=%llu token=%llu\n",
           observed.adapter_epoch, observed.device_generation, observed.open_token);
    return 0;
}
