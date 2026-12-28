/* The Padavan 3.4 GPIO calls of ralink_smi.c on the Linux 4.4 GPIO library. */
#ifndef RT3883_RALINK_GPIO_H
#define RT3883_RALINK_GPIO_H

#include <linux/gpio.h>
#include <linux/mutex.h>

/* One bus transaction at a time; every caller may sleep. */
static DEFINE_MUTEX(smi_bus_mutex);

static inline void ralink_gpio_lock(void)
{
	mutex_lock(&smi_bus_mutex);
}

static inline void ralink_gpio_unlock(void)
{
	mutex_unlock(&smi_bus_mutex);
}

static inline void ralink_gpio_set_pin_direction(u32 pin, u32 output)
{
	if (output)
		gpio_direction_output(pin, gpio_get_value(pin));
	else
		gpio_direction_input(pin);
}

static inline void ralink_gpio_set_pin_value(u32 pin, u32 value)
{
	gpio_set_value(pin, value);
}

static inline u32 ralink_gpio_get_pin_value(u32 pin)
{
	return !!gpio_get_value(pin);
}

#endif
