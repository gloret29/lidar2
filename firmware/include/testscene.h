#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// ============================================================
//  Test d'envoi : mesures fictives d'une pièce de 5 x 4 x 2,5 m
//  avec un meuble, au débit du vrai LiDAR. Ni moteur ni LiDAR.
//  Sans dépendance Arduino : testé sur PC (host/tests/scene_test.cpp).
// ============================================================

constexpr uint32_t TEST_POINTS_PER_S = 4500;
constexpr uint32_t TEST_POINTS = TEST_POINTS_PER_S * 20;
constexpr uint32_t TEST_POINTS_PER_TURN = 900;

struct TestPoint {
    uint16_t rho_mm;
    uint16_t theta_cdeg;  // élévation
    int32_t psi_mdeg;     // azimut
};

/// Distance à l'entrée (enter) ou à la sortie d'un pavé, -1 si manqué.
inline float testBoxDistance(const float d[3], const float lo[3], const float hi[3], bool enter) {
    float t0 = -1e9f, t1 = 1e9f;
    for (int i = 0; i < 3; i++) {
        if (fabsf(d[i]) < 1e-6f) {
            if (lo[i] > 0.0f || hi[i] < 0.0f) return -1.0f;
            continue;
        }
        const float a = lo[i] / d[i], b = hi[i] / d[i];
        t0 = fmaxf(t0, fminf(a, b));
        t1 = fminf(t1, fmaxf(a, b));
    }
    if (t1 < t0 || t1 < 0.0f) return -1.0f;
    return enter ? t0 : t1;
}

inline TestPoint testPoint(uint32_t n) {
    static const float room_lo[3] = {-2.0f, -1.5f, -1.2f}, room_hi[3] = {3.0f, 2.5f, 1.3f};
    static const float box_lo[3] = {1.2f, 0.6f, -1.2f}, box_hi[3] = {1.8f, 1.4f, -0.4f};
    TestPoint p;
    p.theta_cdeg = static_cast<uint16_t>(n % TEST_POINTS_PER_TURN * 36000 / TEST_POINTS_PER_TURN);
    p.psi_mdeg = static_cast<int32_t>(static_cast<uint64_t>(n) * 180000 / TEST_POINTS);
    const float th = p.theta_cdeg * 1.7453293e-4f, psi = p.psi_mdeg * 1.7453293e-5f;
    const float d[3] = {cosf(th) * cosf(psi), cosf(th) * sinf(psi), sinf(th)};
    float rho = testBoxDistance(d, room_lo, room_hi, false);
    const float box = testBoxDistance(d, box_lo, box_hi, true);
    if (box > 0.0f && box < rho) rho = box;
    p.rho_mm = static_cast<uint16_t>(lroundf(rho * 1000.0f));
    return p;
}

// Bilan renvoyé par la station à la fin d'un test.
#define REPORT_MAGIC 0x4252444C  // "LDRB"

#pragma pack(push, 1)
struct TestReport {
    uint32_t magic;
    uint16_t scan_id;
    uint16_t reserved;
    uint32_t points;
    uint32_t packets_missing;
};
#pragma pack(pop)

inline bool testReportParse(const uint8_t* data, size_t len, uint16_t scan_id, TestReport& out) {
    if (len != sizeof(out)) return false;
    memcpy(&out, data, sizeof(out));
    return out.magic == REPORT_MAGIC && out.scan_id == scan_id;
}
