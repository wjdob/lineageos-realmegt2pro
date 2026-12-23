#include "Transaction.h"

#include <algorithm>

namespace realme_gnss::recovery {
namespace {
bool Token(const std::string& value) {
  return !value.empty() && value.size() <= 64 &&
         std::all_of(value.begin(), value.end(), [](char c) {
           return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                  (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.';
         });
}
Result Fail(Result result, std::string* error, const char* message) {
  if (error) *error = message;
  return result;
}
bool HashImage(const std::vector<uint8_t>& image, Sha256 hash, Digest* digest) {
  return hash && hash(image.data(), image.size(), digest->data());
}
}  // namespace

bool Identity::operator==(const Identity& rhs) const {
  return model == rhs.model && project == rhs.project && mode == rhs.mode &&
         abi == rhs.abi && serial == rhs.serial && boot_id == rhs.boot_id &&
         sdk == rhs.sdk && slot == rhs.slot;
}
bool ValidIdentity(const Identity& x) {
  if (x.boot_id.size() != 36) return false;
  for (size_t i = 0; i < x.boot_id.size(); ++i) {
    const char c = x.boot_id[i];
    if (i == 8 || i == 13 || i == 18 || i == 23) {
      if (c != '-') return false;
    } else if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) {
      return false;
    }
  }
  return x.model == "RMX3301" && x.project == "21631" && x.mode == "recovery" &&
         x.abi == "arm64" && x.sdk == 37 && (x.slot == 0 || x.slot == 1) &&
         Token(x.serial) && x.boot_id.size() == 36 && Token(x.boot_id);
}

bool RestoreState(const std::vector<uint8_t>& current,
                  const std::vector<uint8_t>& original, const Profile& profile,
                  Sha256 hash, Patch* target, std::string* error) {
  if (!target || current.size() != original.size()) return false;
  Patch enabled;
  if (!Prepare(original, profile, true, hash, &enabled, error)) return false;
  for (size_t i = 0; i < current.size(); ++i) {
    const bool range =
        (i >= enabled.field_offset && i < enabled.field_offset + 5) ||
        (i >= enabled.checksum_offset && i < enabled.checksum_offset + 32);
    if ((!range && current[i] != original[i]) ||
        (range && current[i] != original[i] &&
         current[i] != enabled.image[i])) {
      if (error)
        *error = "restore state differs outside reviewed old/new bytes";
      return false;
    }
  }
  *target = enabled;
  target->image = original;
  target->changed = current != original;
  return true;
}

Result Run(const Identity& identity, Operation operation, const Backup* backup,
           const Profile& profile, Sha256 hash, IO* io, std::string* error) {
  if (!ValidIdentity(identity) || !io || !hash ||
      (operation != Operation::Enable && operation != Operation::Restore))
    return Fail(Result::Refused, error, "unsupported recovery identity");
  Images before;
  std::array<Patch, 2> targets;
  std::array<Digest, 2> observed;
  bool changed = false;
  for (int slot = 0; slot < 2; ++slot) {
    if (!io->Read(slot, &before[slot]) ||
        !HashImage(before[slot], hash, &observed[slot]))
      return Fail(Result::Refused, error, "NV read/hash failed");
    if (operation == Operation::Enable) {
      if (!Prepare(before[slot], profile, true, hash, &targets[slot], error))
        return Result::Refused;
    } else {
      if (!backup || !RestoreState(before[slot], backup->original[slot],
                                   profile, hash, &targets[slot], error))
        return Result::Refused;
    }
    changed = changed || targets[slot].changed;
  }
  // Pure already-enabled recognition does not require a backup or create a
  // journal.
  if (!changed && operation == Operation::Enable) {
    if (!io->Sync(0) || !io->Sync(1))
      return Fail(Result::WriteFailed, error,
                  "already-enabled durability check failed");
    return Result::Already;
  }
  if (!backup || !(backup->identity == identity) ||
      backup->operation != operation)
    return Fail(Result::BackupFailed, error,
                "missing or stale same-boot backup receipt");
  for (int slot = 0; slot < 2; ++slot) {
    Digest digest;
    Patch inspected;
    if (!HashImage(backup->original[slot], hash, &digest) ||
        digest != backup->original_hash[slot] ||
        observed[slot] != backup->observed_hash[slot] ||
        !Prepare(backup->original[slot], profile, true, hash, &inspected,
                 error) ||
        (operation == Operation::Enable &&
         backup->original[slot] != before[slot]))
      return Fail(Result::BackupFailed, error,
                  "backup image or current preimage differs");
  }
  if (!changed) return Result::Already;
  // Reserve the full readback buffers before any NV write.
  std::vector<uint8_t> current(profile.image_bytes);
  Images expected = before;
  // Check every target and persist every undo record before the first NV write.
  for (int slot = 0; slot < 2; ++slot) {
    if (targets[slot].changed && !io->Writable(slot))
      return Fail(Result::Refused, error,
                  "NV is protected or not writable; protection unchanged");
  }
  for (int slot = 0; slot < 2; ++slot) {
    if (targets[slot].changed &&
        !io->Journal(slot, before[slot], targets[slot], operation))
      return Fail(Result::JournalFailed, error,
                  "durable undo journal unavailable");
  }
  for (int slot = 0; slot < 2; ++slot) {
    if (!io->Read(slot, &current) || current != before[slot])
      return Fail(Result::PreimageChanged, error,
                  "NV changed after backup/journal");
  }
  const int order[2] = {1 - identity.slot, identity.slot};
  for (int slot : order) {
    const Patch& target = targets[slot];
    if (!target.changed) continue;
    if (!io->Write(slot, target.field_offset,
                   target.image.data() + target.field_offset, 5) ||
        !io->Write(slot, target.checksum_offset,
                   target.image.data() + target.checksum_offset, 32) ||
        !io->Sync(slot))
      return Fail(Result::WriteFailed, error,
                  "NV write/sync failed; stop in recovery and restore");
    expected[slot] = target.image;
    for (int verify = 0; verify < 2; ++verify) {
      if (!io->Read(verify, &current) || current != expected[verify])
        return Fail(Result::VerifyFailed, error,
                    "whole NV readback differs; stop in recovery");
    }
  }
  if (error) error->clear();
  return Result::Applied;
}
}  // namespace realme_gnss::recovery
