# Firmware dependency updates

Validate updates on WR1200JS Classic Standard, SQM and IoT before promoting the same source revisions to recipient boards. Use the existing source archive and checksum manifests. Check effective config, ELF and ROMFS, service defaults, Classic controls, profile compatibility and the release bundle. Compare with verified WR1200JS behavior and document any board-specific exclusions.

Start with Zapret2 v1.0.9 and Dropbear 2026.95. Validate the Zapret2 binary and Lua files from the same revision. Then review OpenSSL 3.5 LTS and the curl/QUIC dependencies as a set, followed by DoH, miniupnpd, tcpdump, PCRE2 and inadyn. Review ABI-changing upgrades independently. Nilabsent's Linux 3.4 build results provide comparison evidence for our Linux 4.4.198 recipes.

The Nilabsent upstream updates workflow checks the master revision and latest builder release hourly and on manual dispatch. It opens one repository issue per new revision and release pair. GitHub schedules can be delayed. The workflow does not import sources, change build pins, or trigger firmware builds. Update [the reviewed baseline](../configs/nilabsent-watch.json) after triage.

## Publication after all boards pass

Validate the complete dependency update batch on WR1200JS Classic Standard, SQM and IoT first. Then apply the verified updates to every board in the build catalog, document any board-specific exclusions, and verify each board's profiles and ZIP in the common bundle on main.

Once all affected boards pass and their ZIPs and SHA-256 checksums match the bundle manifest, publish the board releases together. Use the exact validated revision and write the release titles and notes in English. Include the dependency versions, CI run and scope of validation. Use the label **NOT TESTED ON HARDWARE** for builds without physical acceptance.
