// Scanner simulé pour test_reliable.py : la vraie logique de renvoi du firmware
// (firmware/include/replay.h) derrière une liaison qui perd des paquets.
// Usage : scanner_test PORT PAQUETS PERTE_% COUPURE_DEBUT COUPURE_FIN CAPACITE GRAINE
#include <arpa/inet.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#include <vector>

#include "../../firmware/include/protocol.h"
#include "../../firmware/include/replay.h"

static int sock;
static sockaddr_in station{};
static int loss;
static bool cut = false;

static void transmit(const uint8_t* d, size_t n) {
    if (cut || rand() % 100 < loss) return;
    sendto(sock, d, n, 0, reinterpret_cast<sockaddr*>(&station), sizeof(station));
}

int main(int, char** v) {
    const uint32_t packets = atoi(v[2]);
    loss = atoi(v[3]);
    const uint32_t cut_from = atoi(v[4]), cut_to = atoi(v[5]);
    srand(atoi(v[7]));
    sock = socket(AF_INET, SOCK_DGRAM, 0);
    fcntl(sock, F_SETFL, O_NONBLOCK);
    station.sin_family = AF_INET;
    station.sin_port = htons(atoi(v[1]));
    station.sin_addr.s_addr = htonl(INADDR_LOOPBACK);

    PacketStore store;
    std::vector<uint8_t> mem(atoi(v[6]) * sizeof(PacketStore::Slot));
    store.attach(mem.data(), mem.size());
    ReplayQueue replay;
    const uint16_t id = 7;
    uint32_t seq = 0, resent = 0;
    uint8_t buf[992];

    auto emit = [&](uint16_t flags, int count, const void* extra, size_t extra_len) {
        PacketHeader h{};
        h.magic = 0x4C444152;
        h.version = 2;
        h.flags = flags | (id << PKT_SCAN_ID_SHIFT);
        h.sequence = seq;
        h.point_count = count;
        h.psi_start_mdeg = h.psi_end_mdeg = seq * 10;
        for (int i = 0; i < count; i++) {
            RawPoint p{};
            p.rho_mm = 1000 + seq % 4000;
            p.theta_cdeg = i * 300;
            p.intensity = 200;
            memcpy(buf + sizeof(h) + i * sizeof(p), &p, sizeof(p));
        }
        memcpy(buf, &h, sizeof(h));
        if (extra_len) memcpy(buf + sizeof(h), extra, extra_len);
        const size_t n = sizeof(h) + count * sizeof(RawPoint) + extra_len;
        store.put(id, seq++, buf, n);
        transmit(buf, n);
    };
    auto serve = [&](int burst) {
        uint8_t r[512];
        ssize_t n;
        while ((n = recv(sock, r, sizeof(r), 0)) > 0)
            if (!cut) replay.parse(r, n, id, seq);
        uint32_t s;
        while (burst-- > 0 && replay.next(s))
            if (auto* slot = store.get(id, s)) { transmit(slot->data, slot->len); resent++; }
    };

    const float g[3] = {0.0f, 0.0f, -1.0f};
    emit(PKT_FLAG_LEVEL_VALID, 0, g, sizeof(g));
    for (uint32_t i = 0; i < packets; i++) {
        cut = i >= cut_from && i < cut_to;
        emit(i == 0 ? PKT_FLAG_SCAN_START : 0, 120, nullptr, 0);
        serve(8);
        usleep(1000);
    }
    const uint32_t lost = 3;
    emit(PKT_FLAG_SCAN_END, 0, &lost, sizeof(lost));
    cut = false;  // la liaison revient après le paquet de fin
    const time_t end = time(nullptr) + 20;
    while (time(nullptr) < end) {  // tué par le test dès que tout est reçu
        serve(16);
        usleep(5000);
    }
    printf("%u\n", resent);
}
