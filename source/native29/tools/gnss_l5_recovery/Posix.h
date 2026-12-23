#pragma once
#include <memory>

#include "Transaction.h"

namespace realme_gnss::recovery {
bool Hash(const uint8_t* data, size_t size, uint8_t* output);
std::string Hex(const Digest& digest);
bool ReadContext(Identity* identity, std::string* error);
std::string SessionPath();
bool Snapshot(const Identity& identity, IO* io, bool restore,
              std::string* report);
bool ReadBackup(Backup* backup);
std::unique_ptr<IO> CreateIO();
#ifdef REALME_GNSS_HOST_FIXTURE
Profile FixtureProfile();
#endif
}  // namespace realme_gnss::recovery
