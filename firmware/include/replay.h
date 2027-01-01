#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

// ============================================================
//  Renvoi des paquets perdus
//
//  Chaque paquet émis est gardé en PSRAM. La station demande ceux
//  qui lui manquent, par plages de numéros ; ils repartent à
//  l'identique. Sans dépendance Arduino : ce fichier se teste sur
//  un PC (host/tests/scanner_test.cpp). Voir docs/architecture.md.
// ============================================================

#define REPLAY_MAGIC 0x5152444C  // "LDRQ"
#define REPLAY_MAX_RANGES 32

#pragma pack(push, 1)
struct ReplayRequest {
    uint32_t magic;
    uint16_t scan_id;
    uint16_t range_count;
};
struct ReplayRange {
    uint32_t first;
    uint32_t count;  // 0 : tout ce qui suit
};
#pragma pack(pop)

/// Anneau des derniers paquets, dans une zone mémoire fournie.
class PacketStore {
public:
    static constexpr size_t kMaxPacket = 992;
    struct Slot {
        uint32_t sequence;
        uint16_t scan_id;  // 0 : vide
        uint16_t len;
        uint8_t data[kMaxPacket];
    };

    void attach(void* mem, size_t bytes) {
        slots_ = static_cast<Slot*>(mem);
        capacity_ = mem ? bytes / sizeof(Slot) : 0;
        for (size_t i = 0; i < capacity_; i++) slots_[i].scan_id = 0;
    }

    size_t capacity() const { return capacity_; }

    void put(uint16_t scan_id, uint32_t sequence, const uint8_t* data, size_t len) {
        if (!capacity_ || len > kMaxPacket) return;
        Slot& s = slots_[sequence % capacity_];
        s.scan_id = scan_id;
        s.sequence = sequence;
        s.len = static_cast<uint16_t>(len);
        memcpy(s.data, data, len);
    }

    const Slot* get(uint16_t scan_id, uint32_t sequence) const {
        if (!capacity_) return nullptr;
        const Slot& s = slots_[sequence % capacity_];
        return (s.scan_id == scan_id && s.sequence == sequence) ? &s : nullptr;
    }

private:
    Slot* slots_ = nullptr;
    size_t capacity_ = 0;
};

/// Plages demandées par la station. Une nouvelle demande remplace la précédente.
class ReplayQueue {
public:
    void clear() { count_ = index_ = 0; }
    bool pending() const { return index_ < count_; }

    /// `next_sequence` : numéro du prochain paquet à émettre.
    bool parse(const uint8_t* data, size_t len, uint16_t scan_id, uint32_t next_sequence) {
        ReplayRequest r;
        if (len < sizeof(r)) return false;
        memcpy(&r, data, sizeof(r));
        if (r.magic != REPLAY_MAGIC || r.scan_id != scan_id) return false;
        if (r.range_count > REPLAY_MAX_RANGES) return false;
        if (len < sizeof(r) + r.range_count * sizeof(ReplayRange)) return false;

        clear();
        for (uint16_t i = 0; i < r.range_count; i++) {
            ReplayRange g;
            memcpy(&g, data + sizeof(r) + i * sizeof(g), sizeof(g));
            if (g.first >= next_sequence) continue;
            const uint32_t left = next_sequence - g.first;
            if (g.count == 0 || g.count > left) g.count = left;
            ranges_[count_++] = g;
        }
        return true;
    }

    /// Prochain numéro à renvoyer ; false si tout est fait.
    bool next(uint32_t& sequence) {
        if (!pending()) return false;
        ReplayRange& g = ranges_[index_];
        sequence = g.first++;
        if (--g.count == 0) index_++;
        return true;
    }

private:
    ReplayRange ranges_[REPLAY_MAX_RANGES];
    uint16_t count_ = 0;
    uint16_t index_ = 0;
};
