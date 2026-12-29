/* The Band Steering service with the real steering files of MT7628 (2.4 GHz) and MT7610E (5 GHz).
 * The service encodes its requests and decodes the events of the drivers; only the clock and the
 * wireless event queue are replaced. */
#include "coordinator.h"
#include "driver.h"
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr, "FAIL line %d at %llu ms: %s\n", __LINE__, \
	(unsigned long long)now, #x); exit(1); } } while (0)
static const struct wr_band_radio_config radios[2] = {{WR_MT76X2, "ra0", 2}, {WR_MT7610, "rai0", 1}};
/* The values of tools/band-steering/main.c. */
static const struct wr_band_policy_config policy = {-70, 1500, 3000, 10000, 30000};
static struct driver *drivers[2];
static struct { size_t radio; unsigned length; uint8_t message[32]; } queue[4096];
static unsigned queued, handled, client_events;
static struct wr_band_coordinator service;
static uint64_t now = 1000;

static void event(void *context, const uint8_t *message, unsigned length)
{
	REQUIRE(length <= 32 && queued < 4096);
	queue[queued].radio = (size_t)(context == &drivers[1]);
	queue[queued].length = length;
	memcpy(queue[queued++].message, message, length);
}
static int request(size_t radio, enum wr_band_protocol protocol, const struct wr_band_request *r, void *context)
{
	uint8_t message[80];
	int length = wr_band_encode(protocol, r, message, sizeof(message));
	(void)context;
	REQUIRE(length == (radio ? 24 : 32));
	drivers[radio]->request(message, (unsigned)length);
	return 0;
}
/* Returns 0 while the service is healthy, as its loop does. */
static int run(unsigned milliseconds)
{
	uint64_t end = now + milliseconds;
	for (;;) {
		while (handled < queued) {
			struct wr_band_event e;
			int known = wr_band_decode(radios[queue[handled].radio].protocol, queue[handled].message, queue[handled].length, &e);
			REQUIRE(known >= 0);
			if (known && e.type == WR_EVENT_CLIENT) client_events++;
			if (known && wr_band_coordinator_event(&service, queue[handled].radio, &e, now)) return -1;
			handled++;
		}
		queued = handled = 0;
		if (service.session.phase == WR_STOPPED) return 0;
		if (now >= end) return 0;
		now += 100;
		if (wr_band_coordinator_tick(&service, now)) return -1;
	}
}
static void start(void)
{
	queued = handled = 0;
	REQUIRE(!wr_band_coordinator_init(&service, radios, &policy, now, request, NULL));
}
static int quiesce(void)
{
	start();
	REQUIRE(!wr_band_session_quiesce(&service.session, now));
	return !run(4000) && wr_band_session_off_confirmed(&service.session);
}
static int granted(const uint8_t *mac) { return drivers[0]->granted(mac) | drivers[1]->granted(mac) << 1; }

int main(int argc, char **argv)
{
	const uint8_t dual[6] = {2, 0, 0, 0, 0, 1}, single[6] = {2, 0, 0, 0, 0, 2}, far[6] = {2, 0, 0, 0, 0, 3},
		      guest[6] = {2, 0, 0, 0, 0, 4};
	unsigned i;
	REQUIRE(argc == 3);
	for (i = 0; i < 2; ++i) {
		void *library = dlopen(argv[i + 1], RTLD_NOW | RTLD_LOCAL);
		if (!library) { fprintf(stderr, "%s\n", dlerror()); return 1; }
		drivers[i] = dlsym(library, "driver");
		REQUIRE(drivers[i]);
		drivers[i]->event = event;
		drivers[i]->context = &drivers[i];
	}
	/* The user turns the feature on: both drivers run without it and must confirm OFF first. */
	drivers[0]->up(0); drivers[1]->up(0);
	REQUIRE(drivers[0]->authenticate(0, dual, -40) && drivers[1]->authenticate(0, dual, -40));
	REQUIRE(quiesce());
	drivers[0]->down(); drivers[1]->down();
	drivers[0]->up(1); drivers[1]->up(1);
	start();
	REQUIRE(!run(1000) && service.session.phase == WR_ACTIVE);

	/* A dual-band client with a good 5 GHz signal is kept off 2.4 GHz until the time limit. */
	REQUIRE(drivers[1]->authenticate(0, dual, -50) && !drivers[0]->authenticate(0, dual, -40));
	REQUIRE(!run(2500) && granted(dual) == 2 && !drivers[0]->authenticate(0, dual, -40));
	drivers[1]->associate(dual);
	REQUIRE(!run(2000) && granted(dual) == 3 && drivers[0]->authenticate(0, dual, -40));
	/* A 2.4 GHz client waits only the short time. */
	REQUIRE(!drivers[0]->authenticate(0, single, -60) && !run(1000) && !drivers[0]->authenticate(0, single, -60));
	REQUIRE(!run(1000) && drivers[0]->authenticate(0, single, -60) && granted(single) == 1);
	/* A weak 5 GHz signal does not keep a client off 2.4 GHz for longer. */
	REQUIRE(drivers[1]->authenticate(0, far, -85) && !drivers[0]->authenticate(0, far, -70));
	REQUIRE(!run(2000) && drivers[0]->authenticate(0, far, -70));

	/* The guest networks and probe requests stay out of it. */
	REQUIRE(!run(100));
	client_events = 0;
	REQUIRE(drivers[0]->authenticate(1, guest, -40) && drivers[1]->authenticate(1, guest, -40));
	for (i = 0; i < 200; ++i) {
		uint8_t stranger[6] = {6, 0, 0, 0, 1, 0};
		stranger[5] = (uint8_t)i;
		REQUIRE(drivers[0]->probe(stranger, -80) && drivers[1]->probe(stranger, -80));
		if (run(10)) { fprintf(stderr, "FAIL: probe requests stopped the service\n"); return 1; }
	}
	REQUIRE(!run(1000) && !client_events && !granted(guest) && service.session.phase == WR_ACTIVE);

	/* The records of absent clients go; the connected one stays. */
	REQUIRE(!run(130000) && service.session.phase == WR_ACTIVE);
	REQUIRE(!granted(single) && !granted(far) && granted(dual) & 2);

	/* Stop, then confirm OFF again on drivers that are initialized but off, and after a restart without it. */
	REQUIRE(!wr_band_coordinator_stop(&service, now) && !run(4000) && wr_band_session_off_confirmed(&service.session));
	REQUIRE(drivers[0]->authenticate(0, single, -60));
	REQUIRE(quiesce());
	drivers[0]->down(); drivers[1]->down();
	drivers[0]->up(0); drivers[1]->up(0);
	REQUIRE(quiesce());
	puts("PASS the service steers clients through the MT7628 and MT7610E drivers");
	return 0;
}
