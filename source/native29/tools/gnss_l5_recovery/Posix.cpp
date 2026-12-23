#include "Posix.h"

#include <fcntl.h>
#include <linux/fs.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#include <algorithm>
#include <cerrno>
#include <climits>
#include <cstdlib>
#include <cstring>
#include <map>
#include <sstream>
#ifndef REALME_GNSS_HOST_FIXTURE
#include <sys/system_properties.h>

#include "Bindings.h"
#endif
extern "C" unsigned char* SHA256(const unsigned char*, size_t, unsigned char*);

namespace realme_gnss::recovery {
namespace {
constexpr const char* kNames[] = {"oplusstanvbk_a", "oplusstanvbk_b"};
constexpr size_t kSize = 20U * 1024U * 1024U;
class Fd {
 public:
  explicit Fd(int x = -1) : value(x) {}
  ~Fd() {
    if (value >= 0) close(value);
  }
  Fd(const Fd&) = delete;
  Fd& operator=(const Fd&) = delete;
  int value;
};
std::string Path(const char* path) {
#ifdef REALME_GNSS_HOST_FIXTURE
  const char* root = std::getenv("REALME_GNSS_FIXTURE_ROOT");
  return std::string(root ? root : "/missing-fixture") + path;
#else
  return path;
#endif
}
bool ReadAt(int fd, uint8_t* data, size_t size) {
  size_t done = 0;
  while (done < size) {
    ssize_t n = pread(fd, data + done, size - done, done);
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0) return false;
    done += static_cast<size_t>(n);
  }
  return true;
}
bool PrivateDirectory(const std::string& path, mode_t mode = 0700) {
  struct stat st{};
  return !lstat(path.c_str(), &st) && S_ISDIR(st.st_mode) &&
         st.st_uid == geteuid() && (st.st_mode & 0777) == mode;
}
bool ReadPrivate(const std::string& path, size_t size,
                 std::vector<uint8_t>* data) {
  Fd fd(open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW));
  struct stat st{};
  if (fd.value < 0 || fstat(fd.value, &st) || !S_ISREG(st.st_mode) ||
      st.st_uid != geteuid() || st.st_nlink != 1 ||
      (st.st_mode & 0777) != 0600 || st.st_size != static_cast<off_t>(size))
    return false;
  data->resize(size);
  return ReadAt(fd.value, data->data(), size);
}
bool WriteNew(const std::string& path, const std::vector<uint8_t>& data) {
  Fd fd(open(path.c_str(), O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
             0600));
  if (fd.value < 0) return false;
  size_t done = 0;
  while (done < data.size()) {
    ssize_t n = write(fd.value, data.data() + done, data.size() - done);
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0) return false;
    done += static_cast<size_t>(n);
  }
  if (fsync(fd.value)) return false;
  std::vector<uint8_t> actual(data.size());
  return ReadAt(fd.value, actual.data(), actual.size()) && actual == data;
}
std::string TextFile(const std::string& path, size_t limit) {
  Fd fd(open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW));
  if (fd.value < 0) return {};
  std::vector<char> data(limit + 1);
  ssize_t n = read(fd.value, data.data(), data.size());
  if (n <= 0 || static_cast<size_t>(n) > limit) return {};
  return std::string(data.data(), n);
}
std::string Property(const char* name) {
#ifdef REALME_GNSS_HOST_FIXTURE
  return TextFile(Path(("/props/" + std::string(name)).c_str()), 512);
#else
  char value[PROP_VALUE_MAX]{};
  __system_property_get(name, value);
  return value;
#endif
}
bool ParseDigest(const std::string& text, Digest* digest) {
  if (text.size() != 64) return false;
  for (size_t i = 0; i < 32; ++i) {
    unsigned value = 0;
    for (char c : text.substr(2 * i, 2)) {
      if (c >= '0' && c <= '9')
        value = value * 16 + c - '0';
      else if (c >= 'a' && c <= 'f')
        value = value * 16 + c - 'a' + 10;
      else
        return false;
    }
    (*digest)[i] = static_cast<uint8_t>(value);
  }
  return true;
}
bool FixedLibraries() {
#ifndef REALME_GNSS_HOST_FIXTURE
  for (const auto& binding : kRecoveryBindings) {
    Fd fd(open(binding.path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW));
    struct stat st{};
    if (fd.value < 0 || fstat(fd.value, &st) || !S_ISREG(st.st_mode) ||
        st.st_size <= 0 || st.st_size > 64 * 1024 * 1024)
      return false;
    std::vector<uint8_t> bytes(st.st_size);
    Digest digest;
    if (!ReadAt(fd.value, bytes.data(), bytes.size()) ||
        !Hash(bytes.data(), bytes.size(), digest.data()) ||
        Hex(digest) != binding.sha256)
      return false;
  }
#endif
  return true;
}
bool StoreUndo(int slot, const std::vector<uint8_t>& before,
               const Patch& target, Operation operation) {
  const std::string parent = Path("/metadata/ota");
  Fd pfd(open(parent.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW));
  struct stat st{};
  struct statfs fs{};
  if (pfd.value < 0 || fstat(pfd.value, &st) || st.st_uid != geteuid() ||
      ((st.st_mode & 0777) != 0700 && (st.st_mode & 0777) != 0750) ||
      fstatfs(pfd.value, &fs))
    return false;
#ifndef REALME_GNSS_HOST_FIXTURE
  if (fs.f_type != 0xef53) return false;  // Durable ext4 metadata, never tmpfs.
#endif
  if (mkdirat(pfd.value, "realme-gnss-l5", 0700) && errno != EEXIST)
    return false;
  // Persist creation of the journal directory itself, in addition to its files.
  if (fsync(pfd.value)) return false;
  const std::string directory = parent + "/realme-gnss-l5";
  if (!PrivateDirectory(directory)) return false;
  Fd dfd(
      open(directory.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW));
  if (dfd.value < 0) return false;
  Digest old_hash, new_hash;
  if (!Hash(before.data(), before.size(), old_hash.data()) ||
      !Hash(target.image.data(), target.image.size(), new_hash.data()))
    return false;
  std::vector<uint8_t> undo = {
      'R',
      'G',
      'L',
      '5',
      'U',
      'N',
      'D',
      'O',
      '1',
      static_cast<uint8_t>(slot),
      static_cast<uint8_t>(operation == Operation::Restore)};
  for (size_t offset : {target.field_offset, target.checksum_offset})
    for (unsigned i = 0; i < 8; ++i)
      undo.push_back(static_cast<uint8_t>(uint64_t(offset) >> (8 * i)));
  undo.insert(undo.end(), before.begin() + target.field_offset,
              before.begin() + target.field_offset + 5);
  undo.insert(undo.end(), before.begin() + target.checksum_offset,
              before.begin() + target.checksum_offset + 32);
  undo.insert(undo.end(), old_hash.begin(), old_hash.end());
  undo.insert(undo.end(), new_hash.begin(), new_hash.end());
  Digest checksum;
  if (!Hash(undo.data(), undo.size(), checksum.data())) return false;
  undo.insert(undo.end(), checksum.begin(), checksum.end());
  const std::string path = directory + "/" + kNames[slot] + "-" +
                           Hex(old_hash) + "-" + Hex(new_hash) + ".undo";
  struct stat existing{};
  if (!lstat(path.c_str(), &existing)) {
    std::vector<uint8_t> actual;
    if (!ReadPrivate(path, undo.size(), &actual) || actual != undo)
      return false;
    Fd fd(open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW));
    if (fd.value < 0 || fsync(fd.value)) return false;
  } else if (errno != ENOENT || !WriteNew(path, undo))
    return false;
  return fsync(dfd.value) == 0;
}

class PosixIO final : public IO {
 public:
  ~PosixIO() override {
    for (int fd : readers_)
      if (fd >= 0) close(fd);
    for (int fd : writers_)
      if (fd >= 0) close(fd);
  }
  bool Read(int slot, std::vector<uint8_t>* image) override {
    if (!Open(slot)) return false;
    image->resize(kSize);
    return ReadAt(readers_[slot], image->data(), image->size());
  }
  bool Writable(int slot) override {
    if (!Open(slot)) return false;
#ifndef REALME_GNSS_HOST_FIXTURE
    int readonly = 1;
    if (ioctl(readers_[slot], BLKROGET, &readonly) || readonly) return false;
#endif
    // Resolve write access for every changed target before journaling/writing.
    if (writers_[slot] < 0) writers_[slot] = Bound(slot, O_RDWR);
    return writers_[slot] >= 0;
  }
  bool Journal(int slot, const std::vector<uint8_t>& before,
               const Patch& target, Operation op) override {
    if (!Open(slot) || armed_[slot] || before.size() != kSize ||
        target.image.size() != kSize)
      return false;
    Patch checked;
    std::string error;
#ifdef REALME_GNSS_HOST_FIXTURE
    const Profile profile = FixtureProfile();
#else
    const Profile profile = ReviewedProfile();
#endif
    const bool valid =
        op == Operation::Enable
            ? Prepare(before, profile, true, &Hash, &checked, &error)
            : op == Operation::Restore &&
                  RestoreState(before, target.image, profile, &Hash, &checked,
                               &error);
    if (!valid || !checked.changed || !target.changed ||
        checked.image != target.image ||
        checked.field_offset != target.field_offset ||
        checked.checksum_offset != target.checksum_offset)
      return false;
    writer_check_.resize(kSize);
    std::vector<uint8_t> current;
    if (!Read(slot, &current) || current != before ||
        !StoreUndo(slot, before, target, op))
      return false;
    originals_[slot] = before;
    targets_[slot] = target;
    armed_[slot] = true;
    return true;
  }
  bool Write(int slot, size_t offset, const uint8_t* data,
             size_t bytes) override {
    if (failed_ || slot < 0 || slot > 1 || !armed_[slot] ||
        counts_[slot] >= 2 || !data)
      return false;
    const Patch& plan = targets_[slot];
    const size_t wanted_offset =
        counts_[slot] == 0 ? plan.field_offset : plan.checksum_offset;
    const size_t wanted_bytes = counts_[slot] == 0 ? 5 : 32;
    if (offset != wanted_offset || bytes != wanted_bytes ||
        !std::equal(data, data + bytes, plan.image.begin() + offset))
      return false;
    if (counts_[slot] == 0) {
      if (writers_[slot] < 0 || writer_check_.size() != kSize ||
          !ReadAt(writers_[slot], writer_check_.data(), writer_check_.size()) ||
          writer_check_ != originals_[slot])
        return Failed();
    }
    ssize_t n;
    do {
      n = pwrite(writers_[slot], data, bytes, static_cast<off_t>(offset));
    } while (n < 0 && errno == EINTR);
    if (n != static_cast<ssize_t>(bytes)) return Failed();
    ++counts_[slot];
    return true;
  }
  bool Sync(int slot) override {
    return Open(slot) &&
           fsync(writers_[slot] >= 0 ? writers_[slot] : readers_[slot]) == 0;
  }

 private:
  bool Failed() {
    failed_ = true;
    return false;
  }
  bool Open(int slot) {
    if (slot < 0 || slot > 1) return false;
    if (readers_[slot] >= 0) return true;
    readers_[slot] = Bound(slot, O_RDONLY);
    if (readers_[slot] < 0) return false;
    if (flock(readers_[slot], LOCK_EX | LOCK_NB) == 0) return true;
    close(readers_[slot]);
    readers_[slot] = -1;
    return false;
  }
  int Bound(int slot, int flags) {
    std::string path;
#ifdef REALME_GNSS_HOST_FIXTURE
    path = Path(("/blocks/" + std::string(kNames[slot])).c_str());
#else
    char resolved[PATH_MAX];
    const std::string alias =
        "/dev/block/bootdevice/by-name/" + std::string(kNames[slot]);
    if (!realpath(alias.c_str(), resolved)) return -1;
    path = resolved;
    if (path.compare(0, 11, "/dev/block/") ||
        path.find('/', 11) != std::string::npos)
      return -1;
    const std::string name = path.substr(11);
    if (name.empty() || !std::all_of(name.begin(), name.end(), [](char c) {
          return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
        }))
      return -1;
    const std::string metadata =
        "\n" + TextFile("/sys/class/block/" + name + "/uevent", 4096) + "\n";
    if (metadata.find("\nPARTNAME=" + std::string(kNames[slot]) + "\n") ==
        std::string::npos)
      return -1;
#endif
    Fd fd(open(path.c_str(), flags | O_CLOEXEC | O_NOFOLLOW));
    struct stat st{};
    if (fd.value < 0 || fstat(fd.value, &st) || st.st_uid != geteuid() ||
        (st.st_mode & 0002))
      return -1;
#ifdef REALME_GNSS_HOST_FIXTURE
    if (!S_ISREG(st.st_mode) || st.st_size != static_cast<off_t>(kSize))
      return -1;
#else
    uint64_t size = 0;
    if (!S_ISBLK(st.st_mode) || ioctl(fd.value, BLKGETSIZE64, &size) ||
        size != kSize)
      return -1;
    if (metadata.find("\nMAJOR=" + std::to_string(major(st.st_rdev)) + "\n") ==
            std::string::npos ||
        metadata.find("\nMINOR=" + std::to_string(minor(st.st_rdev)) + "\n") ==
            std::string::npos)
      return -1;
#endif
    for (int other = 0; other < 2; ++other)
      if (readers_[other] >= 0) {
        struct stat old{};
        if (fstat(readers_[other], &old)) return -1;
#ifdef REALME_GNSS_HOST_FIXTURE
        const bool same = old.st_dev == st.st_dev && old.st_ino == st.st_ino;
#else
        const bool same = old.st_rdev == st.st_rdev;
#endif
        if ((other == slot) != same) return -1;
      }
    const int result = fd.value;
    fd.value = -1;
    return result;
  }
  int readers_[2] = {-1, -1}, writers_[2] = {-1, -1};
  bool armed_[2] = {false, false}, failed_ = false;
  unsigned counts_[2] = {0, 0};
  std::vector<uint8_t> writer_check_;
  Images originals_;
  std::array<Patch, 2> targets_;
};
}  // namespace

bool Hash(const uint8_t* data, size_t size, uint8_t* output) {
  return SHA256(data, size, output) != nullptr;
}
std::string Hex(const Digest& digest) {
  std::string result;
  for (uint8_t x : digest) {
    result += "0123456789abcdef"[x >> 4];
    result += "0123456789abcdef"[x & 15];
  }
  return result;
}
std::string SessionPath() { return Path("/tmp/realme-gnss-l5-session"); }
std::unique_ptr<IO> CreateIO() { return std::unique_ptr<IO>(new PosixIO); }
bool ReadContext(Identity* identity, std::string* error) {
  Identity x{Property("ro.product.model"),
             Property("ro.boot.prjname"),
             Property("ro.bootmode"),
             Property("ro.bionic.arch"),
             Property("ro.boot.serialno"),
             {},
             0,
             -1};
  if (x.serial.empty()) x.serial = Property("ro.serialno");
  x.boot_id = TextFile(Path("/proc/sys/kernel/random/boot_id"), 64);
  if (!x.boot_id.empty() && x.boot_id.back() == '\n') x.boot_id.pop_back();
  if (Property("ro.build.version.sdk") == "37") x.sdk = 37;
  const std::string slot = Property("ro.boot.slot_suffix");
  if (slot == "_a")
    x.slot = 0;
  else if (slot == "_b")
    x.slot = 1;
  const std::string misc = Path("/dev/block/by-name/misc");
  Fd fd(open(misc.c_str(), O_RDONLY | O_CLOEXEC));
  uint8_t vab[7]{};
  const ssize_t count =
      fd.value >= 0 ? pread(fd.value, vab, sizeof(vab), 32768) : -1;
#ifndef REALME_GNSS_HOST_FIXTURE
  if (geteuid() != 0) {
    if (error) *error = "recovery root required";
    return false;
  }
#endif
  if (!ValidIdentity(x) || !FixedLibraries() || count != 7 || vab[0] != 2 ||
      vab[1] != 176 || vab[2] != 10 || vab[3] != 116 || vab[4] != 86 ||
      vab[5] != 0 || vab[6] > 1) {
    if (error)
      *error = "unsupported recovery, dependencies, identity or VAB state";
    return false;
  }
  *identity = x;
  return true;
}

bool Snapshot(const Identity& identity, IO* io, bool restore,
              std::string* report) {
  if (!ValidIdentity(identity) || !io) return false;
  Images images;
  std::array<Digest, 2> hashes;
  for (int slot = 0; slot < 2; ++slot) {
    Patch patch;
    std::string error;
    if (!io->Read(slot, &images[slot]) ||
        !Hash(images[slot].data(), images[slot].size(), hashes[slot].data()) ||
        (!restore && !Prepare(images[slot],
#ifdef REALME_GNSS_HOST_FIXTURE
                              FixtureProfile(),
#else
                              ReviewedProfile(),
#endif
                              true, &Hash, &patch, &error)))
      return false;
  }
  const std::string directory = SessionPath();
  if (mkdir(directory.c_str(), 0700) || !PrivateDirectory(directory))
    return false;
  for (int slot = 0; slot < 2; ++slot) {
    const std::string name = restore ? "/current-" : "/original-";
    if (!WriteNew(directory + name + (slot ? "b.img" : "a.img"), images[slot]))
      return false;
  }
  std::ostringstream text;
  text << "{\"schema\":1,\"model\":\"" << identity.model << "\",\"project\":\""
       << identity.project
       << "\",\"mode\":\"recovery\",\"abi\":\"arm64\",\"sdk\":37,\"slot\":"
       << identity.slot << ",\"serial\":\"" << identity.serial
       << "\",\"boot_id\":\"" << identity.boot_id << "\",\"sha256_a\":\""
       << Hex(hashes[0]) << "\",\"sha256_b\":\"" << Hex(hashes[1]) << "\"}";
  *report = text.str();
  return true;
}
bool ReadBackup(Backup* backup) {
  const std::string directory = SessionPath();
  if (!PrivateDirectory(directory)) return false;
  const std::string path = directory + "/receipt.txt";
  struct stat st{};
  if (lstat(path.c_str(), &st) || st.st_size <= 0 || st.st_size > 2048)
    return false;
  std::vector<uint8_t> bytes;
  if (!ReadPrivate(path, st.st_size, &bytes)) return false;
  const std::string text(bytes.begin(), bytes.end());
  if (text.back() != '\n') return false;
  std::istringstream stream(text);
  std::string line;
  if (!std::getline(stream, line) || line != "REALME_GNSS_L5_RECEIPT_V1")
    return false;
  const char* names[] = {"operation", "model",      "project",    "mode",
                         "abi",       "sdk",        "slot",       "serial",
                         "boot_id",   "original_a", "original_b", "observed_a",
                         "observed_b"};
  std::map<std::string, std::string> values;
  for (const char* name : names) {
    if (!std::getline(stream, line) ||
        line.compare(0, std::strlen(name) + 1, std::string(name) + "="))
      return false;
    values[name] = line.substr(std::strlen(name) + 1);
  }
  if (!std::getline(stream, line) || line != "END" ||
      std::getline(stream, line))
    return false;
  if (values["operation"] != "enable" && values["operation"] != "restore")
    return false;
  Identity x{values["model"],
             values["project"],
             values["mode"],
             values["abi"],
             values["serial"],
             values["boot_id"],
             values["sdk"] == "37" ? 37 : 0,
             values["slot"] == "0"   ? 0
             : values["slot"] == "1" ? 1
                                     : -1};
  if (!ValidIdentity(x)) return false;
  backup->identity = x;
  backup->operation =
      values["operation"] == "enable" ? Operation::Enable : Operation::Restore;
  for (int slot = 0; slot < 2; ++slot) {
    const std::string suffix = slot ? "b" : "a";
    if (!ParseDigest(values["original_" + suffix],
                     &backup->original_hash[slot]) ||
        !ParseDigest(values["observed_" + suffix],
                     &backup->observed_hash[slot]) ||
        !ReadPrivate(directory + "/original-" + suffix + ".img", kSize,
                     &backup->original[slot]))
      return false;
  }
  return true;
}
#ifdef REALME_GNSS_HOST_FIXTURE
Profile FixtureProfile() {
  Profile profile{kSize, {}};
  ParseDigest(TextFile(Path("/profile.sha256"), 64), &profile.canonical_gnss);
  return profile;
}
#endif
}  // namespace realme_gnss::recovery
