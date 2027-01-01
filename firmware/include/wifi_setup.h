#pragma once

#include <Arduino.h>

/** Réglages réseau saisis au portail et persistés en NVS. */
struct NetworkSettings {
    String udp_host;
    String ota_password;
};

/**
 * Démarre WiFiManager : connexion aux identifiants sauvegardés, ou
 * ouverture d'un portail captif pour configurer le réseau, l'adresse de
 * la station hôte et le mot de passe OTA.
 *
 * Les paramètres du portail sont relus depuis NVS au démarrage et
 * réécrits dès qu'ils sont soumis : ils survivent donc aux redémarrages,
 * ce que WiFiManager ne fait pas de lui-même.
 *
 * @return false si le portail a échoué (l'appelant doit redémarrer)
 */
bool wifiSetup(NetworkSettings& out);

/** Adresse IPv4 d'une station : ni vide, ni diffusion, ni multicast. */
bool networkParseHost(const String& text, IPAddress& out);

/** Enregistre en NVS l'adresse de la station, relue au prochain démarrage. */
bool networkSaveHost(const IPAddress& host);

/** Efface les identifiants Wi-Fi si BOOT est maintenu au démarrage. */
void wifiCheckResetButton();
