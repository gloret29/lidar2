#pragma once

#include <Arduino.h>
#include <IPAddress.h>

// ============================================================
//  Interface web + mise à jour OTA
//
//  Une seule page authentifiée :
//    - commande de balayage (start / stop / rehome / arrêt)
//    - télémétrie live
//    - paramètres de réglage (NVS)
//    - téléversement du firmware et du filesystem LittleFS
//
//  ArduinoOTA (port 3232) reste disponible en parallèle
//  (firmware et LittleFS). L'amorce USB est dans src/seed/.
//  Voir docs/web.md et docs/ota.md.
// ============================================================

struct OtaHooks {
    bool (*is_busy)();
    void (*on_begin)();
    void (*on_abort)();
    IPAddress (*host)();                  // station qui reçoit les points
    bool (*set_host)(const IPAddress&);   // l'applique et l'enregistre
};

bool otaInit(const String& hostname, const String& password, const OtaHooks& hooks);
bool otaInProgress();
