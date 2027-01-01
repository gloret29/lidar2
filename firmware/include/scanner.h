#pragma once

#include <Arduino.h>

#include "settings.h"

// ============================================================
//  Axe de lacet : pilotage du NEMA 17 via TMC2209
// ============================================================

enum class ScanState : uint8_t {
    Idle,
    Levelling,
    Homing,
    Spinup,
    Scanning,
    Returning,
    Testing,  // test d'envoi, moteur au repos
    DirTest,  // essai du sens du moteur
    Done,
    Fault,
};

void scannerInit();

/// Applique les courants depuis les réglages.
void scannerApplySettings(const ScanSettings& s);

/// Efface un défaut. Le moteur reste coupé jusqu'à scannerHome().
void scannerClearFault();

/// Au repos : coupe le moteur après MOTOR_IDLE_OFF_S, ou si le TMC2209 a perdu
/// le 12 V ou ses réglages.
void scannerIdleWatch();

/// Prise de référence sur le fin de course. abort_fn() true => abandon.
bool scannerHome(bool (*abort_fn)() = nullptr);

// Le sens dépend du branchement des bobines : le firmware ne peut pas le
// deviner. Il est vérifié une fois, puis gardé en NVS. D'ici là, ni référence
// ni scan : à l'envers, la tête tirerait sur les câbles pendant 200°.
enum class DirState : uint8_t { Unknown, Ask, Known };
enum class DirAnswer : uint8_t { Clockwise, CounterClockwise, NoMove };

/// Tourne de DIR_TEST_DEG vers la butée, donc dans le sens horaire vu de dessus
/// si le sens est bon, puis attend scannerAnswerDirection().
bool scannerTestDirection(bool (*abort_fn)() = nullptr);

/// Sens observé. Antihoraire : le sens est inversé. false si rien n'est attendu.
bool scannerAnswerDirection(DirAnswer answer);

DirState scannerDirState();
bool scannerDirectionKnown();

/// Ramène la tête au départ puis coupe le moteur. Abandon : moteur coupé sur place.
void scannerReturn(bool (*abort_fn)() = nullptr);

/// Coupe le moteur sans signaler de défaut ; la référence sera à refaire.
void scannerRelease();

/// Dernier défaut, affiché sur la page web. Effacé par scannerClearFault().
void scannerSetError(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
String scannerError();

/// Tension d'alimentation moteur mesurée sur la carte.
float scannerVinVolts();

/// Démarre un balayage continu selon les réglages courants.
/// false (et défaut) si le driver a été coupé depuis la prise de référence.
bool scannerStartSweep();

/// Demande l'arrêt en fin de pas courant (balayage uniquement).
void scannerRequestStop();

/// À appeler périodiquement : avance le moteur selon le profil.
void scannerTick();

/// Coupe l'alimentation du moteur et abandonne le mouvement en cours.
void scannerEmergencyStop();

/// Temps restant avant le prochain pas (0 hors balayage).
uint32_t scannerUsToNextStep();

/// Lecture StallGuard (0..511 typique). -1 si le driver ne répond pas.
int16_t scannerSgResult();

/// true si le TMC2209 répond sur UART (version valide).
bool scannerTmcOk();

/// Dernière version lue par scannerTmcOk() (0 si absent).
uint8_t scannerTmcVersion();

/// true si la broche EN est active (moteur alimenté).
bool scannerMotorEnabled();

/// true si la dernière prise de référence a réussi.
bool scannerHomedOk();

int32_t scannerPsiMdeg();
ScanState scannerState();
void scannerSetState(ScanState s);
