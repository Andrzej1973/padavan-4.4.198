#ifndef WR_STEERING_CHECK_DRIVER_H
#define WR_STEERING_CHECK_DRIVER_H
#include <stdint.h>
/* One radio: the steering code of its driver behind the calls that the driver makes. */
struct driver {
	/* The interface goes up with the BandSteering value of the profile, or down. */
	void (*up)(int steering);
	void (*down)(void);
	/* The private ioctl of the service. */
	void (*request)(const uint8_t *message, unsigned length);
	/* A frame of a client for the main (0) or the guest (1) network. True: the driver goes on with it. */
	int (*probe)(const uint8_t *mac, int8_t rssi);
	int (*authenticate)(int network, const uint8_t *mac, int8_t rssi);
	/* Clients in the MAC table of the driver, and in its steering table. */
	void (*associate)(const uint8_t *mac);
	int (*granted)(const uint8_t *mac);
	/* Set by the caller: a wireless event of the driver. */
	void (*event)(void *context, const uint8_t *message, unsigned length);
	void *context;
};
#endif
