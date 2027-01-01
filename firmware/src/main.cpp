/**
 * Scanner 3D LiDAR DIY — firmware ESP32-S3
 *
 * Le LD19 est monté sur la tranche : son plan de balayage est vertical
 * et contient l'axe de rotation. L'angle interne du LiDAR est donc
 * l'ÉLÉVATION, et l'angle moteur l'AZIMUT. Voir docs/geometry.md.
 *
 * Les points partent en POLAIRE BRUT ; la conversion cartésienne est
 * faite côté hôte, où la calibration reste modifiable après coup.
 *
 * Tâches :
 *   lidar_task    cœur 1  UART LD19 -> file de points
 *   network_task  cœur 0  agrégation -> datagrammes UDP, renvoi des paquets perdus
 *   motion_task   cœur 1  commandes start/stop/rehome/estop
 *   web_task      cœur 0  panneau web + OTA (voir ota.cpp)
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_timer.h>

#include <atomic>

#include "config.h"
#include "control.h"
#include "ld19.h"
#include "imu.h"
#include "ota.h"
#include "protocol.h"
#include "replay.h"
#include "scanner.h"
#include "settings.h"
#include "status.h"
#include "testscene.h"
#include "wifi_setup.h"

namespace {

WiFiUDP udp;
NetworkSettings net_settings;
// Lue par la tâche réseau, modifiée par la page web : un mot de 32 bits atomique.
std::atomic<uint32_t> udp_host{0};

QueueHandle_t point_queue = nullptr;
TaskHandle_t lidar_task_handle = nullptr;
TaskHandle_t network_task_handle = nullptr;

// Propriété de la tâche réseau.
uint32_t packet_sequence = 0;
uint16_t scan_id = 0;
uint32_t packets_sent = 0;
uint32_t packets_resent = 0;
PacketStore store;
ReplayQueue replay;

// Levé par la tâche moteur : la séquence repart de 0 sous un nouveau numéro.
std::atomic<bool> new_scan{false};
std::atomic<uint32_t> points_lost{0};
std::atomic<uint8_t> test_scan{0};  // test : position 1 ou 2, marquée dans chaque paquet
std::atomic<bool> test_reported{false};
std::atomic<uint32_t> test_received{0};
volatile bool level_to_send = false;
float level_vec[3] = {0.0f, 0.0f, 0.0f};
volatile uint16_t lidar_speed_dhz = 0;
volatile uint32_t lidar_last_ms = 0;  // dernière trame valide
// Écrit par la tâche moteur (cœur 1), lu et effacé par le réseau (cœur 0).
std::atomic<uint16_t> pending_flags{0};

volatile bool ota_lock = false;

struct QueuedPoint {
    RawPoint pt;
    uint64_t t_us;
    int32_t psi_mdeg;
};

Ld19Parser g_parser;

bool imuAbortRequested() {
    ScanCommand pending;
    if (!controlTryRecv(pending)) return false;
    if (pending == ScanCommand::EStop) {
        scannerEmergencyStop();
        return true;
    }
    return pending == ScanCommand::Stop;
}

bool pollScanShock(const float g_ref[3]) {
    if (!imuReady()) return false;
    if (!imuDetectShock(g_ref)) return false;
    pending_flags |= PKT_FLAG_SHOCK_DETECTED;
    imuSetShockFlag(true);
    Serial.println("[main] choc détecté — scan suspect");
    return true;
}

void pollScanCommands(bool &estop, bool &stop) {
    ScanCommand pending;
    while (controlTryRecv(pending)) {
        if (pending == ScanCommand::EStop) estop = true;
        if (pending == ScanCommand::Stop) stop = true;
    }
}

void lidarTask(void*) {
    g_parser.begin();
    Ld19Frame frame;

    for (;;) {
        while (Serial1.available()) {
            if (!g_parser.feed(static_cast<uint8_t>(Serial1.read()), frame)) continue;

            lidar_speed_dhz = static_cast<uint16_t>(frame.speed_dps / 36);
            lidar_last_ms = millis();
            statusSetLidarStats(g_parser.framesOk(), g_parser.framesBad(),
                                lidar_speed_dhz);
            ld19SpeedControl(frame.speed_dps / 360.0f);
            // Hors balayage, rien ne part : psi ne décrirait pas le scan.
            if (scannerState() != ScanState::Scanning) continue;

            const uint64_t now = esp_timer_get_time();
            const int32_t psi = scannerPsiMdeg();

            for (int i = 0; i < LD19_POINTS_PER_FRAME; i++) {
                if (frame.points[i].distance_mm == 0) continue;

                QueuedPoint q;
                q.pt.rho_mm = frame.points[i].distance_mm;
                q.pt.theta_cdeg = frame.points[i].angle_cdeg;
                q.pt.intensity = frame.points[i].intensity;
                q.pt.reserved = 0;
                q.pt.dt_us = 0;
                q.t_us = now;
                q.psi_mdeg = psi;
                if (xQueueSend(point_queue, &q, 0) != pdTRUE) statusSetPointsLost(++points_lost);
            }
        }
        statusSetQueueDepth(uxQueueMessagesWaiting(point_queue));
        vTaskDelay(1);
    }
}

bool transmit(const uint8_t* data, size_t len) {
    const uint32_t host = udp_host.load();
    if (host == 0 || WiFi.status() != WL_CONNECTED) return false;
    if (!udp.beginPacket(IPAddress(host), UDP_PORT)) return false;
    udp.write(data, len);
    return udp.endPacket() == 1;
}

// Les points sont déjà en place derrière l'en-tête ; `extra` sert aux paquets
// sans point. Un paquet non parti (Wi-Fi coupé) reste en mémoire : la station
// verra le trou dans la séquence et le redemandera.
void sendPacket(uint8_t* buffer, uint16_t count, uint64_t t_start, int32_t psi_start,
                int32_t psi_end, uint16_t flags, const void* extra, size_t extra_len) {
    PacketHeader h{};
    h.magic = PACKET_MAGIC;
    h.version = PROTOCOL_VERSION;
    h.flags = flags | (test_scan ? PKT_FLAG_TEST : 0) | (test_scan == 2 ? PKT_FLAG_TEST_POS2 : 0) | (scan_id << PKT_SCAN_ID_SHIFT);
    h.sequence = packet_sequence++;
    h.point_count = count;
    h.lidar_speed_dhz = lidar_speed_dhz;
    h.t_start_us = t_start;
    h.psi_start_mdeg = psi_start;
    h.psi_end_mdeg = psi_end;
    memcpy(buffer, &h, sizeof(h));
    if (extra_len) memcpy(buffer + sizeof(h), extra, extra_len);

    const size_t len = sizeof(h) + count * sizeof(RawPoint) + extra_len;
    store.put(scan_id, h.sequence, buffer, len);
    if (transmit(buffer, len)) statusSetPackets(++packets_sent);
}

// Demandes de la station, puis quelques renvois : jamais au point de retarder
// les points en cours d'acquisition.
void serveReplay(int burst) {
    static uint8_t request[sizeof(ReplayRequest) + REPLAY_MAX_RANGES * sizeof(ReplayRange)];
    for (int i = 0; i < 4; i++) {
        const int len = udp.parsePacket();
        if (len <= 0) break;
        // Seule la station configurée est servie.
        const bool known = static_cast<uint32_t>(udp.remoteIP()) == udp_host.load();
        const int n = udp.read(request, sizeof(request));
        udp.flush();
        if (!known || n <= 0) continue;
        TestReport report;
        if (testReportParse(request, n, scan_id, report)) {
            test_received = report.points;
            test_reported = true;
        } else {
            replay.parse(request, n, scan_id, packet_sequence);
        }
    }
    uint32_t sequence;
    while (burst-- > 0 && replay.next(sequence)) {
        const PacketStore::Slot* s = store.get(scan_id, sequence);
        if (!s) continue;  // trop ancien : la station finira par y renoncer
        if (!transmit(s->data, s->len)) {
            replay.clear();  // réseau saturé ou coupé : elle redemandera
            return;
        }
        statusSetResent(++packets_resent);
    }
}

void networkTask(void*) {
    static uint8_t buffer[sizeof(PacketHeader) + POINTS_PER_PACKET * sizeof(RawPoint)];
    static_assert(sizeof(buffer) <= PacketStore::kMaxPacket, "paquet trop grand pour la réserve");
    QueuedPoint q;

    for (;;) {
        uint16_t count = 0;
        uint64_t t_start = 0;
        int64_t fill_start = 0;
        int32_t psi_start = 0, psi_end = 0;

        while (count < POINTS_PER_PACKET) {
            TickType_t wait = pdMS_TO_TICKS(replay.pending() ? 5 : 50);
            if (count > 0) {
                const int64_t left = PACKET_FILL_US - (esp_timer_get_time() - fill_start);
                if (left <= 0) break;
                wait = pdMS_TO_TICKS(left / 1000 + 1);
            }
            if (xQueueReceive(point_queue, &q, wait) != pdTRUE) break;

            if (count == 0) {
                fill_start = esp_timer_get_time();
                t_start = q.t_us;
                psi_start = q.psi_mdeg;
            }
            psi_end = q.psi_mdeg;

            const uint64_t delta = q.t_us - t_start;
            q.pt.dt_us = static_cast<uint16_t>(delta > 65535 ? 65535 : delta);

            memcpy(buffer + sizeof(PacketHeader) + count * sizeof(RawPoint), &q.pt,
                   sizeof(RawPoint));
            count++;
        }

        if (new_scan.exchange(false)) {
            packet_sequence = 0;
            scan_id = scan_id >= 255 ? 1 : scan_id + 1;
            replay.clear();
            packets_resent = 0;
            statusSetResent(0);
        }

        // Vecteur gravité du scan : paquet sans point, suivi de 3 floats.
        if (level_to_send) {
            // Tampon séparé : des points attendent peut-être déjà dans `buffer`.
            uint8_t level_buf[sizeof(PacketHeader) + sizeof(level_vec)];
            sendPacket(level_buf, 0, 0, 0, 0, PKT_FLAG_LEVEL_VALID, level_vec, sizeof(level_vec));
            level_to_send = false;
        }

        uint16_t flags = pending_flags.load();
        if (count > 0) {
            flags &= ~PKT_FLAG_SCAN_END;
            sendPacket(buffer, count, t_start, psi_start, psi_end, flags, nullptr, 0);
            pending_flags &= ~flags;
        } else if ((flags & PKT_FLAG_SCAN_END) && uxQueueMessagesWaiting(point_queue) == 0) {
            // La fin ne part qu'une fois la file vidée, seule.
            const uint32_t lost = points_lost.load();
            uint8_t end_buf[sizeof(PacketHeader) + sizeof(lost)];
            sendPacket(end_buf, 0, 0, 0, 0, flags, &lost, sizeof(lost));
            pending_flags &= ~flags;
        }

        serveReplay(count > 0 ? REPLAY_BURST_SCAN : REPLAY_BURST_IDLE);
    }
}

bool lidarSilent() { return millis() - lidar_last_ms > LIDAR_SILENCE_MS; }

bool lidarSpeedOk() {
    const float target = settings().lidar_hz;
    return fabsf(lidar_speed_dhz / 10.0f - target) <= target * LIDAR_SPEED_TOL;
}

// Laisse partir la fin du scan précédent avant de remettre la séquence à 0.
void beginTransmission(uint8_t test) {
    for (int i = 0; i < 20 && (pending_flags & PKT_FLAG_SCAN_END); i++) vTaskDelay(pdMS_TO_TICKS(50));
    points_lost = 0;
    statusSetPointsLost(0);
    test_scan = test;
    if (!test) statusSetTest(TestStatus{});
    new_scan = true;
    pending_flags |= PKT_FLAG_SCAN_START;
    imuSetShockFlag(false);
}

// Test d'envoi : mesures fictives, même chemin et même débit qu'un vrai scan.
void runSendTest(uint8_t position) {
    const ScanState before = scannerState();
    scannerSetState(ScanState::Testing);
    TestStatus t;
    t.result = TestResult::Running;
    t.total = TEST_POINTS;
    t.position = position;
    statusSetTest(t);
    beginTransmission(position);
    // Le numéro de scan change dans la tâche réseau : aucun point avant.
    for (int i = 0; i < 40 && new_scan; i++) vTaskDelay(pdMS_TO_TICKS(50));
    test_reported = false;

    bool estop = false, stop = false;
    const int64_t t0 = esp_timer_get_time();
    for (uint32_t n = 0; n < TEST_POINTS && !stop && !estop;) {
        const int64_t now = esp_timer_get_time();
        const uint32_t due = min<int64_t>((now - t0) * TEST_POINTS_PER_S / 1000000, TEST_POINTS);
        for (; n < due; n++) {
            const TestPoint p = testPoint(n, position - 1);
            QueuedPoint q{};
            q.pt.rho_mm = p.rho_mm;
            q.pt.theta_cdeg = p.theta_cdeg;
            q.pt.intensity = 200;
            q.t_us = now;
            q.psi_mdeg = p.psi_mdeg;
            if (xQueueSend(point_queue, &q, 0) != pdTRUE) statusSetPointsLost(++points_lost);
        }
        t.sent = n;
        statusSetTest(t);
        pollScanCommands(estop, stop);
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    pending_flags |= PKT_FLAG_SCAN_END;

    // La station répond une fois les paquets manquants récupérés.
    for (int i = 0; i < 200 && !test_reported && !stop && !estop; i++) {
        pollScanCommands(estop, stop);
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    t.received = test_reported ? test_received.load() : 0;
    t.result = stop || estop ? TestResult::Stopped
               : test_reported ? TestResult::Received : TestResult::NoReply;
    statusSetTest(t);
    Serial.printf("[main] test d'envoi : %s, %u points reçus sur %u\n", testResultName(t.result),
                  static_cast<unsigned>(t.received), static_cast<unsigned>(t.sent));
    scannerSetState(before == ScanState::Fault ? ScanState::Fault : ScanState::Idle);
}

bool runScanSequence() {
    if (ota_lock) {
        Serial.println("[main] balayage refusé : OTA en cours");
        return false;
    }

    scannerClearFault();
    if (!scannerDirectionKnown()) {
        scannerSetError("sens du moteur à vérifier d'abord");
        scannerSetState(ScanState::Fault);
        return false;
    }
    // Inutile de niveler et de tourner si le capteur ne parle pas.
    if (lidarSilent()) {
        scannerSetError("LiDAR muet : vérifier son câble et son alimentation");
        scannerSetState(ScanState::Fault);
        return false;
    }

    beginTransmission(0);

    float g_ref[3] = {0.0f, 0.0f, -1.0f};
    if (imuReady()) {
        scannerSetState(ScanState::Levelling);
        if (!imuMeasureLevel(g_ref, imuAbortRequested)) {
            scannerSetError("mise à niveau interrompue ou scanner instable");
            pending_flags |= PKT_FLAG_SCAN_END;
            scannerSetState(ScanState::Fault);
            return false;
        }
        memcpy(level_vec, g_ref, sizeof(level_vec));
        level_to_send = true;
        imuStoreLevelRef(g_ref);
    } else {
        Serial.println("[main] IMU absent — nivellement ignoré");
    }

    if (!scannerHome(imuAbortRequested)) {
        Serial.println("[main] homing échoué");
        pending_flags |= PKT_FLAG_SCAN_END;
        return false;
    }

    // Une commande Stop/EStop pendant le homing a pu arriver.
    ScanCommand pending;
    while (controlTryRecv(pending)) {
        if (pending == ScanCommand::EStop) {
            scannerEmergencyStop();
            pending_flags |= PKT_FLAG_SCAN_END;
            return false;
        }
        if (pending == ScanCommand::Stop) {
            pending_flags |= PKT_FLAG_SCAN_END;
            scannerSetState(ScanState::Idle);
            return false;
        }
    }

    Serial.println("[main] montée en vitesse du LiDAR");
    scannerSetState(ScanState::Spinup);
    bool lidar_ok = false;
    uint32_t ok0 = g_parser.framesOk(), bad0 = g_parser.framesBad();
    for (int i = 1; i <= LIDAR_SPINUP_MAX_S * 10 && !lidar_ok; i++) {
        bool estop = false, stop = false;
        pollScanCommands(estop, stop);
        if (estop) {
            scannerEmergencyStop();
            pending_flags |= PKT_FLAG_SCAN_END;
            return false;
        }
        if (stop) {
            scannerSetState(ScanState::Idle);
            pending_flags |= PKT_FLAG_SCAN_END;
            return false;
        }
        if (imuHasLevelRef()) pollScanShock(g_ref);
        vTaskDelay(pdMS_TO_TICKS(100));
        if (i % 10) continue;
        // Verdict chaque seconde : vitesse proche de la consigne, 90 % de trames saines.
        const uint32_t ok = g_parser.framesOk() - ok0, bad = g_parser.framesBad() - bad0;
        ok0 += ok;
        bad0 += bad;
        lidar_ok = i >= LIDAR_SPINUP_MIN_S * 10 && !lidarSilent() && lidarSpeedOk() &&
                   ok >= bad * 9;
    }
    if (!lidar_ok) {
        if (lidarSilent())
            scannerSetError("LiDAR muet : vérifier son câble et son alimentation");
        else if (!lidarSpeedOk())
            scannerSetError("LiDAR à %.1f Hz au lieu de %.1f : vérifier le fil PWM, ou régler la "
                            "fréquence sur la valeur mesurée",
                            lidar_speed_dhz / 10.0f, settings().lidar_hz);
        else
            scannerSetError("LiDAR : trop de trames abîmées, vérifier son câble");
        scannerRelease();
        pending_flags |= PKT_FLAG_SCAN_END;
        scannerSetState(ScanState::Fault);
        return false;
    }

    if (!scannerStartSweep()) {
        pending_flags |= PKT_FLAG_SCAN_END;
        return false;
    }
    bool stopped = false;
    while (scannerState() == ScanState::Scanning) {
        bool estop = false, stop = false;
        pollScanCommands(estop, stop);
        stopped |= stop;
        if (estop) {
            scannerEmergencyStop();
            pending_flags |= PKT_FLAG_SCAN_END;
            return false;
        }
        if (stop) scannerRequestStop();
        if (imuHasLevelRef()) pollScanShock(g_ref);
        scannerTick();
        // Entre deux pas, rendre le cœur aux tâches moins prioritaires (LED, suivi).
        if (scannerUsToNextStep() > 2000)
            vTaskDelay(1);
        else
            taskYIELD();
    }
    if (scannerState() == ScanState::Fault) {
        pending_flags |= PKT_FLAG_SCAN_END;
        return false;
    }

    if (imuHasLevelRef()) {
        Serial.println("[main] contrôle IMU post-balayage");
        const uint32_t t0 = millis();
        while (millis() - t0 < 2000) {
            pollScanShock(g_ref);
            bool estop = false, stop = false;
            pollScanCommands(estop, stop);
            stopped |= stop;
            if (estop) {
                scannerEmergencyStop();
                pending_flags |= PKT_FLAG_SCAN_END;
                return false;
            }
            vTaskDelay(pdMS_TO_TICKS(5));
        }
    }

    pending_flags |= PKT_FLAG_SCAN_END;
    // Scan arrêté à la main : la tête ne bouge plus. Sinon retour au départ.
    // Dans les deux cas le moteur est coupé : il ne chauffe plus les pièces.
    if (stopped)
        scannerRelease();
    else if (scannerState() == ScanState::Done)
        scannerReturn(imuAbortRequested);
    if (scannerState() == ScanState::Done) scannerSetState(ScanState::Idle);
    Serial.println("[main] scan terminé");
    return true;
}

void motionTask(void*) {
    // Au démarrage on reste au repos : l'OTA et le panneau web sont
    // immédiatement joignables. Plus de balayage automatique — un scan
    // se lance depuis http://lidar-scanner.local/
    Serial.println("[main] en attente de commande (web / API)");
    scannerSetState(ScanState::Idle);

    for (;;) {
        ScanCommand cmd;
        if (!controlWait(cmd, 500)) {
            scannerIdleWatch();
            continue;
        }
        if (ota_lock && cmd != ScanCommand::EStop) {
            Serial.println("[main] commande ignorée : OTA en cours");
            continue;
        }

        switch (cmd) {
            case ScanCommand::Start:
                runScanSequence();
                break;
            case ScanCommand::Test:
                runSendTest(1);
                break;
            case ScanCommand::Test2:
                runSendTest(2);
                break;
            case ScanCommand::Rehome:
                scannerClearFault();
                if (scannerHome(imuAbortRequested)) scannerSetState(ScanState::Idle);
                break;
            case ScanCommand::DirTest:
                scannerClearFault();
                scannerTestDirection(imuAbortRequested);
                break;
            case ScanCommand::Stop:
                scannerRequestStop();
                break;
            case ScanCommand::EStop:
                scannerEmergencyStop();
                break;
        }
    }
}

bool otaIsBusy() {
    switch (scannerState()) {
        case ScanState::Levelling:
        case ScanState::Homing:
        case ScanState::Spinup:
        case ScanState::Scanning:
        case ScanState::Returning:
        case ScanState::Testing:
        case ScanState::DirTest:
            return true;
        default:
            return false;
    }
}

IPAddress hostGet() { return IPAddress(udp_host.load()); }

bool hostSet(const IPAddress& host) {
    if (!networkSaveHost(host)) return false;
    udp_host = static_cast<uint32_t>(host);
    Serial.printf("[main] points envoyés à %s:%d\n", host.toString().c_str(), UDP_PORT);
    return true;
}

void otaOnBegin() {
    ota_lock = true;
    controlSend(ScanCommand::EStop);
    scannerEmergencyStop();
    if (lidar_task_handle) vTaskSuspend(lidar_task_handle);
    if (network_task_handle) vTaskSuspend(network_task_handle);
}

void otaOnAbort() {
    if (lidar_task_handle) vTaskResume(lidar_task_handle);
    if (network_task_handle) vTaskResume(network_task_handle);
    ota_lock = false;
    Serial.println("[main] mise à jour abandonnée");
}

}  // namespace

void setup() {
    Serial.begin(115200);
    delay(500);
    Serial.printf("\n[lidar-scanner] démarrage — firmware %s\n", FIRMWARE_VERSION);

    settingsLoad();

    Serial1.setRxBufferSize(4096);  // avant begin(), sinon ignoré
    Serial1.begin(LIDAR_BAUD, SERIAL_8N1, LIDAR_RX_PIN, -1);

    scannerInit();
    settingsApplyHardware();
    imuInit();

    wifiCheckResetButton();
    if (!wifiSetup(net_settings)) {
        Serial.println("[wifi] redémarrage dans 3 s");
        delay(3000);
        ESP.restart();
    }
    WiFi.setSleep(false);  // alimenté en permanence : demandes de renvoi reçues sans délai
    udp.begin(UDP_PORT);
    scan_id = static_cast<uint16_t>(esp_random() % 255 + 1);  // ne pas reprendre celui d'avant

    size_t bytes = REPLAY_BYTES;
    void* mem = nullptr;
    while (bytes > 200000 && !(mem = ps_malloc(bytes))) bytes /= 2;
    store.attach(mem, bytes);
    Serial.printf("[main] réserve de renvoi : %u paquets\n",
                  static_cast<unsigned>(store.capacity()));

    // Le portail accepte aussi un nom : il est résolu une fois, ici.
    IPAddress host;
    if (networkParseHost(net_settings.udp_host, host) ||
        (WiFi.hostByName(net_settings.udp_host.c_str(), host) == 1)) {
        udp_host = static_cast<uint32_t>(host);
        Serial.printf("[main] points envoyés à %s:%d\n", host.toString().c_str(), UDP_PORT);
    } else {
        Serial.println("[main] station introuvable : indiquer son adresse dans la page web");
    }

    controlInit();
    otaInit(OTA_HOSTNAME, OtaHooks{otaIsBusy, otaOnBegin, otaOnAbort, hostGet, hostSet});

    point_queue = xQueueCreate(2048, sizeof(QueuedPoint));
    if (!point_queue) {
        Serial.println("[main] création de la file impossible");
        ESP.restart();
    }

    xTaskCreatePinnedToCore(lidarTask, "lidar", 4096, nullptr, 5, &lidar_task_handle,
                            1);
    xTaskCreatePinnedToCore(networkTask, "network", 4096, nullptr, 3,
                            &network_task_handle, 0);
    xTaskCreatePinnedToCore(motionTask, "motion", 4096, nullptr, 4, nullptr, 1);

    Serial.println("[lidar-scanner] prêt — ouvrir http://lidar-scanner.local/");
}

void loop() {
    static uint32_t last = 0;
    // LED : allumée pendant un balayage.
    pinMode(STATUS_LED_PIN, OUTPUT);
    digitalWrite(STATUS_LED_PIN, scannerState() == ScanState::Scanning ? HIGH : LOW);
    if (millis() - last > 2000) {
        last = millis();
        const DeviceStatus d = statusSnapshot();
        Serial.printf("[stat] %s  psi=%.2f  LiDAR=%.1fHz  file=%u  crc=%u/%u%s\n",
                      scanStateName(d.state), d.psi_deg, d.lidar_hz_meas,
                      static_cast<unsigned>(d.queue_depth),
                      static_cast<unsigned>(d.frames_ok),
                      static_cast<unsigned>(d.frames_bad),
                      otaInProgress() ? "  [OTA]" : "");
    }
    vTaskDelay(pdMS_TO_TICKS(100));
}
