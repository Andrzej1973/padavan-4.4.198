/* Message layout: pinned c25283e9 driver declarations, target ABI runs
 * 37177074123 and 37177297548. Explicit byte encoding avoids host ABI padding.
 * This original adapter implements the documented wire fields independently.
 */
#include "protocol.h"
#include <string.h>

static int valid_interface(const char *name)
{
    size_t n;
    if (!name) return 0;
    for (n = 0; n < 16 && name[n]; ++n) {
        unsigned char c = (unsigned char)name[n];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.')) return 0;
    }
    return n > 0 && n < 16;
}

/* MT7610E donor at d2c58462 has a 24-byte message on MIPS o32.
 * Grant readback is provided by the pinned driver extension.
 */
static int encode_mt7610(const struct wr_band_request *r, uint8_t *out, size_t capacity)
{
    uint8_t action;

    if (capacity < WR_MT7610_MESSAGE_SIZE || r->enabled > 1) return -1;
    switch (r->command) {
    case WR_QUERY: action = 4; break;
    case WR_ENABLE: action = 9; break;
    case WR_ADD: action = 2; break;
    case WR_DELETE: action = 3; break;
    case WR_IDLE_QUERY:
    case WR_GRANT_QUERY:
        if (!r->cookie || r->table_index >= 64) return -1;
        action = r->command == WR_IDLE_QUERY ? 0x70 : 0x72;
        break;
    default: return -1;
    }

    memset(out, 0, WR_MT7610_MESSAGE_SIZE);
    out[0] = action;
    if (r->command == WR_ENABLE) out[1] = r->enabled;
    if (r->command == WR_ADD || r->command == WR_DELETE ||
        r->command == WR_IDLE_QUERY || r->command == WR_GRANT_QUERY)
        memcpy(out + 16, r->mac, 6);
    if (r->command == WR_IDLE_QUERY || r->command == WR_GRANT_QUERY) {
        unsigned i;
        out[10] = r->table_index;
        for (i = 0; i < 4; ++i) out[12 + i] = (uint8_t)(r->cookie >> (8 * i));
    }
    return WR_MT7610_MESSAGE_SIZE;
}

int wr_band_encode(enum wr_band_protocol protocol, const struct wr_band_request *r,
                   uint8_t *out, size_t capacity)
{
    size_t size;
    uint8_t action;
    if (!r || !out || !valid_interface(r->interface_name)) return -1;
    if (protocol == WR_MT7610) return encode_mt7610(r, out, capacity);
    if (protocol == WR_MT76X2) size = 32;
    else if (protocol == WR_MT76X3) size = 80;
    else return -1;
    if (capacity < size || r->enabled > 1) return -1;
    switch (r->command) {
    case WR_QUERY: action = protocol == WR_MT76X2 ? 6 : 8; break;
    case WR_ENABLE: action = protocol == WR_MT76X2 ? 11 : 12; break;
    case WR_ADD: action = 2; break;
    case WR_DELETE: action = 3; break;
    case WR_IDLE_QUERY:
        if (!r->cookie || r->table_index >= 64) return -1;
        action = protocol == WR_MT76X2 ? 4 : 0x70;
        break;
    case WR_GRANT_QUERY:
        if (!r->cookie || r->table_index >= 64) return -1;
        action = 0x72;
        break;
    case WR_HEARTBEAT:
        if (protocol != WR_MT76X3) return -1;
        action = 16; /* HEARTBEAT_MONITOR in the pinned mt76x3 ACTION_CODE. */
        break;
    default: return -1;
    }
    memset(out, 0, size);
    out[0] = action;
    if (protocol == WR_MT76X2) {
        if (r->command == WR_ENABLE) out[3] = r->enabled;
        if (r->command == WR_ADD || r->command == WR_DELETE) {
            out[2] = r->table_index;
            memcpy(out + 24, r->mac, 6);
        }
    } else {
        if (r->command == WR_QUERY || r->command == WR_HEARTBEAT)
            memcpy(out + 8, r->interface_name, strlen(r->interface_name));
        if (r->command == WR_ENABLE) {
            out[8] = r->band;
            out[9] = r->channel;
            out[10] = r->enabled;
            out[11] = r->mode;
            memcpy(out + 12, r->interface_name, strlen(r->interface_name));
        }
        if (r->command == WR_ADD || r->command == WR_DELETE) {
            out[8] = r->table_index;
            memcpy(out + 9, r->mac, 6);
        }
    }
    if (r->command == WR_IDLE_QUERY || r->command == WR_GRANT_QUERY) {
        size_t index = protocol == WR_MT76X2 ? 2 : 8;
        size_t mac = protocol == WR_MT76X2 ? 24 : 10;
        unsigned i;
        out[index] = r->table_index;
        memcpy(out + mac, r->mac, 6);
        /* Legacy handler echoes its unused Time field; modern extension Cookie. */
        for (i = 0; i < 4; ++i) out[16 + i] = (uint8_t)(r->cookie >> (8 * i));
    }
    return (int)size;
}
