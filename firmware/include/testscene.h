#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// ============================================================
//  Test d'envoi : mesures fictives d'une pièce en L meublée, vue de
//  deux positions, au débit du vrai LiDAR. Ni moteur ni LiDAR.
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

struct TestBox { float lo[3], hi[3]; };

// Pièce de 6 x 5 x 2,5 m, en L : un bloc plein occupe un angle.
constexpr TestBox TEST_ROOM = {{0.0f, 0.0f, 0.0f}, {6.0f, 5.0f, 2.5f}};
constexpr TestBox TEST_BOXES[] = {
    {{4.0f, 3.4f, 0.0f}, {6.0f, 5.0f, 2.5f}},      // angle du L
    {{0.0f, 3.5f, 0.0f}, {0.6f, 4.8f, 2.0f}},      // armoire
    {{1.2f, 0.0f, 0.0f}, {3.2f, 0.9f, 0.42f}},     // canapé
    {{1.2f, 0.0f, 0.42f}, {3.2f, 0.22f, 0.85f}},   // dossier
    {{5.5f, 1.0f, 0.0f}, {6.0f, 2.4f, 0.85f}},     // buffet
    {{3.9f, 0.9f, 0.0f}, {4.15f, 1.15f, 2.5f}},    // poteau
    {{1.9f, 2.9f, 0.70f}, {3.3f, 3.7f, 0.75f}},    // plateau de la table
    {{1.95f, 2.95f, 0.0f}, {2.03f, 3.03f, 0.70f}}, // ses pieds
    {{3.17f, 2.95f, 0.0f}, {3.25f, 3.03f, 0.70f}},
    {{1.95f, 3.57f, 0.0f}, {2.03f, 3.65f, 0.70f}},
    {{3.17f, 3.57f, 0.0f}, {3.25f, 3.65f, 0.70f}},
};

// Deux positions du scanner dans cette pièce, pour essayer l'assemblage.
struct TestPose { float x, y, z, yaw_deg; };
constexpr uint8_t TEST_POSES = 2;
constexpr TestPose TEST_POSE[TEST_POSES] = {{1.4f, 1.9f, 1.2f, 0.0f}, {4.7f, 2.4f, 1.2f, 35.0f}};

/// n-ième mesure vue depuis la position pos (0 ou 1).
inline TestPoint testPoint(uint32_t n, uint8_t pos) {
    const TestPose& o = TEST_POSE[pos < TEST_POSES ? pos : 0];
    TestPoint p;
    p.theta_cdeg = static_cast<uint16_t>(n % TEST_POINTS_PER_TURN * 36000 / TEST_POINTS_PER_TURN);
    p.psi_mdeg = static_cast<int32_t>(static_cast<uint64_t>(n) * 180000 / TEST_POINTS);
    const float th = p.theta_cdeg * 1.7453293e-4f;
    const float az = p.psi_mdeg * 1.7453293e-5f + o.yaw_deg * 1.7453293e-2f;
    const float d[3] = {cosf(th) * cosf(az), cosf(th) * sinf(az), sinf(th)};
    const float from[3] = {o.x, o.y, o.z};
    auto distance = [&](const TestBox& b, bool enter) {
        float lo[3], hi[3];
        for (int i = 0; i < 3; i++) {
            lo[i] = b.lo[i] - from[i];
            hi[i] = b.hi[i] - from[i];
        }
        return testBoxDistance(d, lo, hi, enter);
    };
    float rho = distance(TEST_ROOM, false);
    for (const TestBox& b : TEST_BOXES) {
        const float r = distance(b, true);
        if (r > 0.0f && r < rho) rho = r;
    }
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
