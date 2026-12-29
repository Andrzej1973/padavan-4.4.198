#include <stdio.h>
#include <string.h>
#include "mimini-ethernet-plan.h"

/* Print the R1CM swconfig values for a caller to stage before apply. */
int main(int argc, char **argv)
{
    struct r1cm_switch_vlan vlan[2];
    unsigned index, port, wan = 0;
    int repeater = 0;

    if (argc != 2)
        return 2;
    if (!strcmp(argv[1], "repeater"))
        repeater = 1;
    else if (strlen(argv[1]) == 1 && argv[1][0] >= '0' && argv[1][0] <= '2')
        wan = (unsigned)(argv[1][0] - '0');
    else
        return 2;
    if (!r1cm_switch_plan(wan, repeater, vlan))
        return 2;

    for (index = 0; index < 2; ++index) {
        printf("vlan %u:", index + 1);
        for (port = 0; port < 7; ++port) {
            uint32_t bit = UINT32_C(1) << port;
            if (vlan[index].members & bit)
                printf(" %u%s", port, vlan[index].untagged & bit ? "" : "t");
        }
        putchar('\n');
    }
    for (port = 0; port < 7; ++port)
        printf("pvid %u: %u\n", port, r1cm_switch_pvid(vlan, port));
    return 0;
}
