#include <cstring>
#include <iostream>
#include <sstream>

#include "Posix.h"

using namespace realme_gnss;
using namespace realme_gnss::recovery;
namespace {
int Error(const std::string& reason, int code = 2) {
  std::cerr << "GNSS L5 refused: " << reason << "\n";
  std::cout << "{\"state\":\"refused\",\"reason\":\"" << reason << "\"}\n";
  return code;
}
Profile CurrentProfile() {
#ifdef REALME_GNSS_HOST_FIXTURE
  return FixtureProfile();
#else
  return ReviewedProfile();
#endif
}
}  // namespace
int main(int argc, char** argv) {
  if (argc != 2)
    return Error("expected inspect, snapshot, enable or restore command", 64);
  const std::string command = argv[1];
  if (command == "--self-test") {
    Digest digest;
    if (!Hash(reinterpret_cast<const uint8_t*>("abc"), 3, digest.data()) ||
        Hex(digest) !=
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
      return Error("SHA256 self-test failed");
    std::cout << "{\"sha256_self_test\":true}\n";
    return 0;
  }
  if (command != "--inspect" && command != "--snapshot" &&
      command != "--snapshot-restore" && command != "--enable" &&
      command != "--restore")
    return Error("unknown command", 64);
  Identity identity;
  std::string error;
  if (!ReadContext(&identity, &error)) return Error(error);
  auto io = CreateIO();
  if (command == "--snapshot" || command == "--snapshot-restore") {
    std::string report;
    if (!Snapshot(identity, io.get(), command == "--snapshot-restore", &report))
      return Error("snapshot failed; existing session or unsupported NV");
    std::cout << report << "\n";
    return 0;
  }
  if (command == "--inspect") {
    std::ostringstream report;
    report << "{\"state\":\"inspected\",\"slots\":[";
    for (int slot = 0; slot < 2; ++slot) {
      std::vector<uint8_t> image;
      Patch patch;
      Digest hash;
      if (!io->Read(slot, &image) ||
          !Prepare(image, CurrentProfile(), true, &Hash, &patch, &error) ||
          !Hash(image.data(), image.size(), hash.data()))
        return Error("unsupported or corrupt NV image");
      if (slot) report << ",";
      report << "{\"slot\":\"" << (slot ? "b" : "a")
             << "\",\"enabled\":" << (patch.changed ? "false" : "true")
             << ",\"bytes\":" << image.size() << ",\"sha256\":\"" << Hex(hash)
             << "\"}";
    }
    report << "]}";
    std::cout << report.str() << "\n";
    return 0;
  }
  Backup backup;
  const bool has_backup = ReadBackup(&backup);
  const Operation operation =
      command == "--enable" ? Operation::Enable : Operation::Restore;
  const Result result = Run(identity, operation, has_backup ? &backup : nullptr,
                            CurrentProfile(), &Hash, io.get(), &error);
  if (result != Result::Already && result != Result::Applied)
    return Error(error.empty() ? "operation refused" : error,
                 static_cast<int>(result) + 10);
  std::cout << "{\"state\":\""
            << (result == Result::Already ? "already-correct" : "applied")
            << "\",\"operation\":\""
            << (operation == Operation::Enable ? "enable" : "restore")
            << "\",\"boot_slot_changed\":false,\"reboot_requested\":false}\n";
  return 0;
}
