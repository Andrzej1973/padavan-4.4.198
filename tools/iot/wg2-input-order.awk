# Input: IPv4 iptables-save -t filter. Output: one --noflush transaction.
# A final live IoT prefix check remains mandatory after applying the output.
function host(value, octets, i) {
    if (length(value) <= 3 || substr(value, length(value) - 2) != "/32") return 0
    value = substr(value, 1, length(value) - 3)
    if (split(value, octets, "[.]") != 4) return 0
    for (i = 1; i <= 4; i++)
        if (octets[i] !~ /^(0|[1-9][0-9]?[0-9]?)$/ || octets[i] > 255) return 0
    return 1
}
/^\*filter$/ { filter++; in_filter = 1; next }
/^COMMIT$/ && in_filter { in_filter = 0; committed++; next }
in_filter && /^-A INPUT / {
    position++
    if (position == 1) {
        if (NF == 16 && $3 == "-s" && host($4) && $5 == "-d" && host($6) &&
            $7 == "-i" && $8 == "wg2" && $9 == "-p" && $10 == "tcp" &&
            $11 == "-m" && $12 == "tcp" && $13 == "--dport" &&
            $14 == port && port ~ /^[1-9][0-9]*$/ && port <= 65535 &&
            $15 == "-j" && $16 == "ACCEPT") legacy = $0
        next
    }
    if (!legacy || prefix_end) next
    if ($0 ~ / -i (br-iot|ra2) /) {
        last = position
        if ($0 == "-A INPUT -i ra2 -j DROP") direct_drop++
        if ($0 == "-A INPUT -i br-iot -j DROP") bridge_drop++
    } else prefix_end = 1
}
END {
    if (filter != 1 || committed != 1 || in_filter ||
        !legacy || direct_drop != 1 || bridge_drop != 1) exit
    print "*filter"
    print "-D INPUT " substr(legacy, 10)
    print "-I INPUT " last " " substr(legacy, 10)
    print "COMMIT"
}
