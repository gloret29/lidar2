#include "scanner.h"

#include <Preferences.h>
#include <TMCStepper.h>
#include <esp_timer.h>
#include <freertos/semphr.h>
#include <stdarg.h>

#include "config.h"

namespace {

HardwareSerial tmc_serial(2);
TMC2209Stepper driver(&tmc_serial, 0.11f, TMC_ADDRESS);

volatile int32_t position_steps = 0;
volatile ScanState state = ScanState::Idle;
volatile bool stop_requested = false;

int32_t target_steps = 0;
char last_error[160] = "";
portMUX_TYPE error_mux = portMUX_INITIALIZER_UNLOCKED;

uint32_t step_interval_us = 0;
uint64_t next_step_us = 0;

uint16_t i_scan_ma = CURRENT_SCAN_MA;
uint16_t i_home_ma = CURRENT_HOMING_MA;
volatile uint8_t tmc_version = 0;
volatile bool homed_ok = false;

volatile bool dir_known = false;
volatile bool dir_invert = false;
volatile bool dir_ask = false;
constexpr char kNsMotor[] = "motor";

// away : s'éloigne de la butée (sens du balayage), sinon revient vers elle.
void setDirection(bool away) { digitalWrite(DIR_PIN, away != dir_invert ? HIGH : LOW); }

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

// Le TMC2209 perd ses réglages si le 12 V est coupé pendant que l'USB alimente
// l'ESP32 : tout est donc renvoyé avant chaque prise de référence.
void configureDriver(uint16_t ma) {
    UartLock lock;
    driver.begin();
    driver.I_scale_analog(false);  // référence interne : le courant suit rms_current()
    driver.toff(4);
    driver.blank_time(24);
    driver.rms_current(ma);
    driver.microsteps(MICROSTEPS);
    driver.en_spreadCycle(false);
    driver.pwm_autoscale(true);
}

// Relit les micropas dans le driver. Après une coupure (ou sans réponse), le
// bit mstep_reg_select vaut 0 : le moteur ferait 8 micropas, soit le double d'angle.
bool driverConfigured() {
    UartLock lock;
    constexpr uint32_t MSTEP_REG_SELECT = 1u << 7;
    return (driver.GCONF() & MSTEP_REG_SELECT) && driver.microsteps() == MICROSTEPS;
}

// Alimentation moteur perdue : trois mesures basses de suite, à 20 ms d'écart.
bool supplyLost() {
    static uint32_t last_ms = 0;
    static uint8_t low = 0;
    const uint32_t now = millis();
    if (now - last_ms < 20) return false;
    if (now - last_ms > 200) low = 0;  // première mesure d'un mouvement
    last_ms = now;
    low = scannerVinVolts() < VIN_MIN_V ? low + 1 : 0;
    return low >= 3;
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

// Un pas cadencé ; false si l'arrêt a été demandé ou l'alimentation perdue.
bool timedStep(uint32_t interval, bool (*abort_fn)()) {
    if (supplyLost()) {
        scannerSetError("alimentation 12 V du moteur perdue");
        scannerEmergencyStop();
        return false;
    }
    if (stop_requested || (abort_fn && abort_fn())) return false;
    pulse();
    // Attente passive, puis fin précise : le cœur reste disponible.
    const int64_t fin = esp_timer_get_time() + interval;
    while (fin - esp_timer_get_time() > 2000) vTaskDelay(1);
    const int64_t reste = fin - esp_timer_get_time();
    if (reste > 0) delayMicroseconds(static_cast<uint32_t>(reste));
    return true;
}

}  // namespace

void scannerInit() {
    pinMode(STEP_PIN, OUTPUT);
    pinMode(DIR_PIN, OUTPUT);
    pinMode(EN_PIN, OUTPUT);
    digitalWrite(EN_PIN, HIGH);
    pinMode(ENDSTOP_PIN, INPUT);  // rappel R7 sur la carte
    uart_mutex = xSemaphoreCreateMutex();

    Preferences prefs;
    prefs.begin(kNsMotor, true);
    dir_known = prefs.getBool("dir_ok", false);
    dir_invert = prefs.getBool("dir_inv", false);
    prefs.end();

    tmc_serial.begin(115200, SERIAL_8N1, TMC_RX_PIN, TMC_TX_PIN);
    configureDriver(i_scan_ma);

    // Moteur laissé coupé : si le 12 V n'est pas encore là, ces réglages sont
    // perdus. scannerHome() l'active après les avoir renvoyés et relus.
    state = ScanState::Idle;
    scannerTmcOk();
    Serial.printf("[scanner] TMC2209 version 0x%02X\n", tmc_version);
}

void scannerApplySettings(const ScanSettings& s) {
    i_scan_ma = s.current_scan_ma;
    i_home_ma = s.current_homing_ma;
    setCurrent(i_scan_ma);
}

void scannerSetError(const char* fmt, ...) {
    char text[sizeof(last_error)];
    va_list args;
    va_start(args, fmt);
    vsnprintf(text, sizeof(text), fmt, args);
    va_end(args);
    portENTER_CRITICAL(&error_mux);
    memcpy(last_error, text, sizeof(last_error));
    portEXIT_CRITICAL(&error_mux);
    Serial.printf("[scanner] DÉFAUT : %s\n", text);
}

String scannerError() {
    char text[sizeof(last_error)];
    portENTER_CRITICAL(&error_mux);
    memcpy(text, last_error, sizeof(text));
    portEXIT_CRITICAL(&error_mux);
    return String(text);
}

void scannerClearFault() {
    portENTER_CRITICAL(&error_mux);
    last_error[0] = '\0';
    portEXIT_CRITICAL(&error_mux);
    if (state == ScanState::Fault) state = ScanState::Idle;
}

void scannerRelease() {
    digitalWrite(EN_PIN, HIGH);
    homed_ok = false;
}

void scannerReturn(bool (*abort_fn)()) {
    stop_requested = false;
    state = ScanState::Returning;
    Serial.println("[scanner] retour au départ");
    setDirection(false);
    delay(50);
    const uint32_t interval = intervalFor(RETURN_SPEED_DEG_S);
    // La butée arrête aussi le retour, au cas où des pas auraient été perdus.
    while (position_steps > 0 && !endstopActive()) {
        if (!timedStep(interval, abort_fn)) break;
        position_steps--;
    }
    scannerRelease();
    if (state == ScanState::Returning) state = ScanState::Idle;
}

void scannerIdleWatch() {
    static uint32_t idle_since = 0;
    if (!scannerMotorEnabled()) {
        idle_since = 0;
        return;
    }
    if (idle_since == 0) idle_since = millis() | 1;
    if (millis() - idle_since > MOTOR_IDLE_OFF_S * 1000UL) {
        idle_since = 0;
        scannerRelease();
        Serial.println("[scanner] moteur coupé au repos");
        return;
    }
    if (scannerVinVolts() >= VIN_MIN_V && driverConfigured()) return;
    delay(5);  // une mesure ou une trame perturbée ne suffit pas
    if (scannerVinVolts() >= VIN_MIN_V && driverConfigured()) return;
    scannerRelease();
    Serial.println("[scanner] 12 V coupé au repos : moteur désactivé, référence à refaire");
}

float scannerVinVolts() {
    return analogReadMilliVolts(VIN_SENSE_PIN) * VIN_DIVIDER / 1000.0f;
}

bool scannerHome(bool (*abort_fn)()) {
    stop_requested = false;
    homed_ok = false;
    state = ScanState::Homing;

    auto fault = [](const char* why) {
        digitalWrite(EN_PIN, HIGH);
        setCurrent(i_scan_ma);
        state = ScanState::Fault;
        scannerSetError("prise de référence impossible : %s", why);
        return false;
    };

    if (!dir_known) return fault("sens du moteur à vérifier d'abord");
    if (scannerVinVolts() < VIN_MIN_V) return fault("tension moteur insuffisante (bloc 12 V branché ?)");
    if (!scannerTmcOk()) return fault("TMC2209 absent (UART)");
    configureDriver(i_home_ma);
    if (!driverConfigured()) return fault("réglage du TMC2209 refusé (micropas)");
    digitalWrite(EN_PIN, LOW);

    const uint32_t interval = intervalFor(HOMING_SPEED_DEG_S);
    auto step = [&]() { return timedStep(interval, abort_fn); };
    auto abandon = []() {
        setCurrent(i_scan_ma);
        if (state == ScanState::Homing) state = ScanState::Idle;
        Serial.println("[scanner] homing interrompu");
        return false;
    };

    // 1. Déjà sur la butée : s'en écarter.
    if (endstopActive()) {
        setDirection(true);
        for (int32_t i = 0; endstopActive(); i++) {
            if (i > static_cast<int32_t>(STEPS_PER_DEGREE * 15))
                return fault("fin de course toujours ouvert (absent ou fil coupé)");
            if (!step()) return abandon();
        }
    }

    // 2. Revenir vers la butée, sans dépasser la course du câble.
    setDirection(false);
    for (int32_t i = 0; !endstopActive(); i++) {
        if (i > static_cast<int32_t>(STEPS_PER_DEGREE * HOMING_MAX_DEG))
            return fault("fin de course jamais atteint");
        if (!step()) return abandon();
    }

    // 3. Dégager : ce point devient le zéro.
    delay(50);
    setDirection(true);
    for (int32_t i = 0; i < static_cast<int32_t>(STEPS_PER_DEGREE * HOMING_BACKOFF_DEG); i++)
        if (!step()) return abandon();

    position_steps = 0;
    setCurrent(i_scan_ma);
    state = ScanState::Idle;
    homed_ok = true;
    Serial.println("[scanner] référence trouvée");
    return true;
}

bool scannerTestDirection(bool (*abort_fn)()) {
    stop_requested = false;
    dir_ask = false;
    state = ScanState::DirTest;
    auto fault = [](const char* why) {
        scannerRelease();
        setCurrent(i_scan_ma);
        state = ScanState::Fault;
        scannerSetError("essai du sens impossible : %s", why);
        return false;
    };
    if (scannerVinVolts() < VIN_MIN_V) return fault("tension moteur insuffisante (bloc 12 V branché ?)");
    if (!scannerTmcOk()) return fault("TMC2209 absent (UART)");
    if (endstopActive())
        return fault("fin de course appuyé (écarter la tête à la main) ou fil coupé");
    configureDriver(i_home_ma);
    if (!driverConfigured()) return fault("réglage du TMC2209 refusé (micropas)");

    setDirection(false);
    digitalWrite(EN_PIN, LOW);
    delay(50);
    const uint32_t interval = intervalFor(HOMING_SPEED_DEG_S);
    bool complete = true;
    for (int32_t i = 0; i < static_cast<int32_t>(STEPS_PER_DEGREE * DIR_TEST_DEG) && complete; i++) {
        if (endstopActive()) break;
        complete = timedStep(interval, abort_fn);
    }
    scannerRelease();
    setCurrent(i_scan_ma);
    if (state == ScanState::DirTest) state = ScanState::Idle;
    dir_ask = complete;
    Serial.println(complete ? "[scanner] essai du sens : réponse attendue" : "[scanner] essai du sens interrompu");
    return complete;
}

bool scannerAnswerDirection(DirAnswer answer) {
    if (!dir_ask) return false;
    dir_ask = false;
    if (answer == DirAnswer::NoMove) return true;
    if (answer == DirAnswer::CounterClockwise) dir_invert = !dir_invert;
    dir_known = true;
    Preferences prefs;
    prefs.begin(kNsMotor, false);
    prefs.putBool("dir_inv", dir_invert);
    prefs.putBool("dir_ok", true);
    prefs.end();
    Serial.printf("[scanner] sens du moteur enregistré%s\n", dir_invert ? " (inversé)" : "");
    return true;
}

DirState scannerDirState() {
    return dir_ask ? DirState::Ask : dir_known ? DirState::Known : DirState::Unknown;
}

bool scannerDirectionKnown() { return dir_known; }

bool scannerStartSweep() {
    if (scannerVinVolts() < VIN_MIN_V || !driverConfigured()) {
        scannerSetError("balayage refusé : le moteur a perdu son alimentation 12 V");
        scannerEmergencyStop();
        state = ScanState::Fault;
        return false;
    }
    const ScanSettings& s = settings();
    stop_requested = false;
    target_steps = static_cast<int32_t>(s.scan_end_deg * STEPS_PER_DEGREE);
    step_interval_us = intervalFor(s.scan_speed_deg_s);
    next_step_us = esp_timer_get_time();
    digitalWrite(EN_PIN, LOW);
    setDirection(true);
    setCurrent(i_scan_ma);
    state = ScanState::Scanning;
    Serial.printf("[scanner] balayage : %d pas, %.1f deg/s jusqu'à %.0f deg\n",
                  target_steps, s.scan_speed_deg_s, s.scan_end_deg);
    return true;
}

void scannerRequestStop() { stop_requested = true; }

void scannerTick() {
    if (state != ScanState::Scanning) return;

    if (supplyLost()) {
        scannerSetError("alimentation 12 V perdue pendant le balayage");
        scannerEmergencyStop();
        return;
    }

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
        state == ScanState::Spinup || state == ScanState::Returning ||
        state == ScanState::DirTest)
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
    // Lu à chaque fois : le driver peut être alimenté après l'ESP32.
    UartLock lock;
    const uint8_t v = driver.version();
    tmc_version = v == 0xFF ? 0 : v;
    return tmc_version != 0;
}

uint8_t scannerTmcVersion() { return tmc_version; }

bool scannerMotorEnabled() { return digitalRead(EN_PIN) == LOW; }

bool scannerHomedOk() { return homed_ok; }

int32_t scannerPsiMdeg() {
    return static_cast<int32_t>(position_steps * 1000.0f / STEPS_PER_DEGREE);
}

ScanState scannerState() { return state; }

void scannerSetState(ScanState s) { state = s; }
