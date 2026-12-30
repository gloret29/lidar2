#include "scanner.h"

#include <TMCStepper.h>
#include <esp_timer.h>
#include <freertos/semphr.h>

#include "config.h"

namespace {

HardwareSerial tmc_serial(2);
TMC2209Stepper driver(&tmc_serial, 0.11f, TMC_ADDRESS);

volatile int32_t position_steps = 0;
volatile ScanState state = ScanState::Idle;
volatile bool stop_requested = false;

int32_t target_steps = 0;
uint32_t step_interval_us = 0;
uint64_t next_step_us = 0;

uint16_t i_scan_ma = CURRENT_SCAN_MA;
uint16_t i_home_ma = CURRENT_HOMING_MA;
uint8_t tmc_version = 0;
bool tmc_ok = false;
volatile bool homed_ok = false;

// Le panneau web et la tâche moteur partagent l'UART du TMC2209.
SemaphoreHandle_t uart_mutex = nullptr;
struct UartLock {
    UartLock() { xSemaphoreTake(uart_mutex, portMAX_DELAY); }
    ~UartLock() { xSemaphoreGive(uart_mutex); }
};

void setCurrent(uint16_t ma) {
    UartLock lock;
    driver.rms_current(ma);
}

bool endstopActive() { return digitalRead(ENDSTOP_PIN) == ENDSTOP_ACTIVE; }

inline void pulse() {
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(3);
    digitalWrite(STEP_PIN, LOW);
}

uint32_t intervalFor(float deg_per_s) {
    const float steps_per_s = deg_per_s * STEPS_PER_DEGREE;
    return static_cast<uint32_t>(1e6f / steps_per_s);
}

}  // namespace

void scannerInit() {
    pinMode(STEP_PIN, OUTPUT);
    pinMode(DIR_PIN, OUTPUT);
    pinMode(EN_PIN, OUTPUT);
    digitalWrite(EN_PIN, HIGH);
    pinMode(ENDSTOP_PIN, INPUT);  // rappel R22 sur la carte
    uart_mutex = xSemaphoreCreateMutex();

    tmc_serial.begin(115200, SERIAL_8N1, TMC_RX_PIN, TMC_TX_PIN);
    driver.begin();
    driver.I_scale_analog(false);  // référence interne : le courant suit rms_current()
    driver.toff(4);
    driver.blank_time(24);
    driver.rms_current(i_scan_ma);
    driver.microsteps(MICROSTEPS);
    driver.en_spreadCycle(false);
    driver.pwm_autoscale(true);

    digitalWrite(EN_PIN, LOW);
    state = ScanState::Idle;
    tmc_version = driver.version();
    tmc_ok = (tmc_version != 0 && tmc_version != 0xFF);
    Serial.printf("[scanner] TMC2209 version 0x%02X\n", tmc_version);
}

void scannerApplySettings(const ScanSettings& s) {
    i_scan_ma = s.current_scan_ma;
    i_home_ma = s.current_homing_ma;
    setCurrent(i_scan_ma);
}

void scannerEnable() {
    digitalWrite(EN_PIN, LOW);
    if (state == ScanState::Fault) state = ScanState::Idle;
}

float scannerVinVolts() {
    return analogReadMilliVolts(VIN_SENSE_PIN) * VIN_DIVIDER / 1000.0f;
}

bool scannerHome(bool (*abort_fn)()) {
    stop_requested = false;
    homed_ok = false;
    state = ScanState::Homing;

    auto fault = [](const char* why) {
        setCurrent(i_scan_ma);
        state = ScanState::Fault;
        Serial.printf("[scanner] ÉCHEC du homing : %s\n", why);
        return false;
    };

    if (scannerVinVolts() < VIN_MIN_V) return fault("tension moteur insuffisante (USB-C 12/15 V ?)");
    if (!scannerTmcOk()) return fault("TMC2209 absent (UART)");
    digitalWrite(EN_PIN, LOW);
    setCurrent(i_home_ma);

    const uint32_t interval = intervalFor(HOMING_SPEED_DEG_S);
    // Un pas ; false si l'arrêt a été demandé entre-temps.
    auto step = [&]() {
        if (stop_requested || (abort_fn && abort_fn())) return false;
        pulse();
        // Attente passive, puis fin précise : le cœur reste disponible.
        const int64_t fin = esp_timer_get_time() + interval;
        while (fin - esp_timer_get_time() > 2000) vTaskDelay(1);
        const int64_t reste = fin - esp_timer_get_time();
        if (reste > 0) delayMicroseconds(static_cast<uint32_t>(reste));
        return true;
    };
    auto abandon = []() {
        setCurrent(i_scan_ma);
        if (state == ScanState::Homing) state = ScanState::Idle;
        Serial.println("[scanner] homing interrompu");
        return false;
    };

    // 1. Déjà sur la butée : s'en écarter.
    if (endstopActive()) {
        digitalWrite(DIR_PIN, HIGH);
        for (int32_t i = 0; endstopActive(); i++) {
            if (i > static_cast<int32_t>(STEPS_PER_DEGREE * 15))
                return fault("fin de course toujours ouvert (absent ou fil coupé)");
            if (!step()) return abandon();
        }
    }

    // 2. Revenir vers la butée, sans dépasser la course du câble.
    digitalWrite(DIR_PIN, LOW);
    for (int32_t i = 0; !endstopActive(); i++) {
        if (i > static_cast<int32_t>(STEPS_PER_DEGREE * HOMING_MAX_DEG))
            return fault("fin de course jamais atteint");
        if (!step()) return abandon();
    }

    // 3. Dégager : ce point devient le zéro.
    delay(50);
    digitalWrite(DIR_PIN, HIGH);
    for (int32_t i = 0; i < static_cast<int32_t>(STEPS_PER_DEGREE * HOMING_BACKOFF_DEG); i++)
        if (!step()) return abandon();

    position_steps = 0;
    setCurrent(i_scan_ma);
    state = ScanState::Idle;
    homed_ok = true;
    Serial.println("[scanner] référence trouvée");
    return true;
}

void scannerStartSweep() {
    const ScanSettings& s = settings();
    stop_requested = false;
    target_steps = static_cast<int32_t>(s.scan_end_deg * STEPS_PER_DEGREE);
    step_interval_us = intervalFor(s.scan_speed_deg_s);
    next_step_us = esp_timer_get_time();
    digitalWrite(EN_PIN, LOW);
    digitalWrite(DIR_PIN, HIGH);
    setCurrent(i_scan_ma);
    state = ScanState::Scanning;
    Serial.printf("[scanner] balayage : %d pas, %.1f deg/s jusqu'à %.0f deg\n",
                  target_steps, s.scan_speed_deg_s, s.scan_end_deg);
}

void scannerRequestStop() { stop_requested = true; }

void scannerTick() {
    if (state != ScanState::Scanning) return;

    const uint64_t now = esp_timer_get_time();
    if (now < next_step_us) return;

    if (stop_requested || position_steps >= target_steps) {
        state = ScanState::Done;
        Serial.println(stop_requested ? "[scanner] balayage arrêté"
                                      : "[scanner] balayage terminé");
        return;
    }

    pulse();
    position_steps++;
    next_step_us += step_interval_us;

    if (now > next_step_us + step_interval_us) next_step_us = now + step_interval_us;
}

uint32_t scannerUsToNextStep() {
    if (state != ScanState::Scanning) return 0;
    const uint64_t now = esp_timer_get_time();
    return now >= next_step_us ? 0 : static_cast<uint32_t>(next_step_us - now);
}

void scannerEmergencyStop() {
    stop_requested = true;
    digitalWrite(EN_PIN, HIGH);
    homed_ok = false;
    if (state == ScanState::Scanning || state == ScanState::Homing ||
        state == ScanState::Spinup)
        state = ScanState::Fault;
    Serial.println("[scanner] arrêt d'urgence : moteur désactivé");
}

int16_t scannerSgResult() {
    // Indication de charge seulement : la référence vient du fin de course.
    UartLock lock;
    const uint32_t raw = driver.SG_RESULT();
    if (raw > 1023) return -1;
    return static_cast<int16_t>(raw);
}

bool scannerTmcOk() {
    if (!tmc_ok) return false;
    UartLock lock;
    const uint8_t v = driver.version();
    return v != 0 && v != 0xFF;
}

uint8_t scannerTmcVersion() { return tmc_version; }

bool scannerMotorEnabled() { return digitalRead(EN_PIN) == LOW; }

bool scannerHomedOk() { return homed_ok; }

int32_t scannerPsiMdeg() {
    return static_cast<int32_t>(position_steps * 1000.0f / STEPS_PER_DEGREE);
}

ScanState scannerState() { return state; }

void scannerSetState(ScanState s) { state = s; }
