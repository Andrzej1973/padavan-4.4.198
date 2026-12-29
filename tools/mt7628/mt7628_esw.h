/* The frame engine starts the switch of the MT7628; see mt7628_esw.c. */
#ifndef MT7628_ESW_H
#define MT7628_ESW_H

struct device_node;

int mt7628_esw_start(struct device_node *node);

#endif
