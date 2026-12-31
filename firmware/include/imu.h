#pragma once

#include <Arduino.h>

// ============================================================
//  MPU6050 (GY-521) — sur la carte, solidaire du boîtier, I2C
//
//  Nivellement statique au début de chaque scan et détection
//  de choc pendant le balayage. Voir docs/calibration.md § 4.
// ============================================================

/// Initialise le bus I2C et le capteur. Renvoie false si absent.
bool imuInit();

bool imuReady();

/// Moyenne IMU_LEVEL_SAMPLES à IMU_SAMPLE_HZ (≈10 s).
/// Remplit g avec le vecteur gravité normalisé (repère capteur).
/// Échoue si le capteur bouge ou si |g| s'écarte trop de 1 g.
/// abort_fn() true => abandon (Stop / EStop).
bool imuMeasureLevel(float g[3], bool (*abort_fn)() = nullptr);

/// Angle en degrés entre deux vecteurs gravité (normalisés en interne).
float imuTiltDeg(const float ref[3], const float cur[3]);

/// true si le trépied a bougé de plus de IMU_SHOCK_DEG vs ref.
bool imuDetectShock(const float ref[3]);

/// Moyenne courte (10 échantillons) pour la télémétrie live.
bool imuReadGravity(float g[3]);

void imuStoreLevelRef(const float g[3]);
bool imuHasLevelRef();
void imuGetLevelRef(float g[3]);

void imuSetShockFlag(bool v);
bool imuShockFlag();
