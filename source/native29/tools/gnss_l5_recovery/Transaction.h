#pragma once
#include <array>

#include "GnssNvbkPatch.h"

namespace realme_gnss::recovery {
using Images = std::array<std::vector<uint8_t>, 2>;
struct Identity {
  std::string model, project, mode, abi, serial, boot_id;
  int sdk = 0, slot = -1;
  bool operator==(const Identity& rhs) const;
};
enum class Operation { Enable, Restore };
struct Backup {
  Identity identity;
  Operation operation;
  Images original;
  std::array<Digest, 2> original_hash, observed_hash;
};
enum class Result {
  Already = 0,
  Applied = 1,
  Refused = 2,
  BackupFailed = 3,
  JournalFailed = 4,
  PreimageChanged = 5,
  WriteFailed = 6,
  VerifyFailed = 7,
};
class IO {
 public:
  virtual ~IO() = default;
  virtual bool Read(int slot, std::vector<uint8_t>* image) = 0;
  virtual bool Writable(int slot) = 0;
  // Must durably save an immutable undo record before any partition write.
  virtual bool Journal(int slot, const std::vector<uint8_t>& before,
                       const Patch& target, Operation operation) = 0;
  // Backends independently constrain offsets, lengths and bytes to that plan.
  virtual bool Write(int slot, size_t offset, const uint8_t* bytes,
                     size_t size) = 0;
  virtual bool Sync(int slot) = 0;
};
bool ValidIdentity(const Identity& identity);
bool RestoreState(const std::vector<uint8_t>& current,
                  const std::vector<uint8_t>& original, const Profile& profile,
                  Sha256 hash, Patch* target, std::string* error);
Result Run(const Identity& identity, Operation operation, const Backup* backup,
           const Profile& profile, Sha256 hash, IO* io, std::string* error);
}  // namespace realme_gnss::recovery
