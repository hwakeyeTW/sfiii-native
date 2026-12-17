// Linux, no game modules. Exercise the linked runtime, not a test emitter.
#include <unistd.h>
#ifdef SF3_BOOT_FIXTURE
#include "saturn.h"
#include <sys/stat.h>

int main(int argc, char** argv) {
    if (argc != 3 || chdir(argv[1]) || mkdir("out", 0700)) return 90;
    g_cfg.out = "out";
    g_cfg.realtime = false;
    if (argv[2][0] == 'm') {
        // Same rendered FATAL from a different call site must not qualify.
        const char other[] = "call to %08X, not an entry of an active module (from pr %08X)";
        sat_fatal(other, 0x1234ABCDu, 0u);
    }
    sh2_call_unknown(g_master, 0x1234ABCDu);
    return 91;
}
#else
#include "test.h"
#include <cerrno>
#include <cstdlib>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <spawn.h>
#include <string>
#include <sys/wait.h>
#include <vector>

namespace {
struct Scratch {
    char dir[64] = "/tmp/sf3-boot-XXXXXX";
    bool owned = ::mkdtemp(dir) != nullptr;
    ~Scratch() {
        if (!owned) return;
        std::error_code ec;
        std::filesystem::remove_all(dir, ec);
        CHECK_EQ(ec.value(), 0);
    }
};

// A bound only on this tiny fixture's expected files, not a product log limit.
bool read_small(const std::string& path, std::string& bytes) {
    std::ifstream file(path, std::ios::binary);
    char buf[4096];
    file.read(buf, sizeof buf);
    if (!file.eof() || file.bad()) return false;
    bytes.assign(buf, file.gcount());
    return true;
}

bool capture(std::vector<std::string> env, std::string& log, bool mimic = false) {
    Scratch scratch;
    if (!scratch.owned) return false;
    std::string base = std::string(scratch.dir) + "/";
    std::vector<char*> vars;
    for (auto& item : env) vars.push_back(item.data());
    vars.push_back(nullptr); // No inherited trace, dump or diagnostic settings.
    char exe[] = SF3_BOOT_FIXTURE_PATH;
    char mode[] = {mimic ? 'm' : 'r', 0};
    char* args[] = {exe, scratch.dir, mode, nullptr};
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions)) return false;
    constexpr int flags = O_WRONLY | O_CREAT | O_EXCL;
    pid_t child;
    bool launched =
        !posix_spawn_file_actions_addopen(&actions, 1, (base + "stdout").c_str(), flags, 0600) &&
        !posix_spawn_file_actions_addopen(&actions, 2, (base + "stderr").c_str(), flags, 0600) &&
        !posix_spawn(&child, exe, &actions, nullptr, args, vars.data());
    CHECK_EQ(posix_spawn_file_actions_destroy(&actions), 0);
    if (!launched) return false;
    int status;
    pid_t waited;
    do { waited = waitpid(child, &status, 0); } while (waited < 0 && errno == EINTR);
    std::string out, hw;
    return waited == child && WIFEXITED(status) && WEXITSTATUS(status) == 1 &&
           read_small(base + "stdout", out) && out.empty() &&
           read_small(base + "stderr", log) && read_small(base + "out/hw-log.txt", hw) &&
           hw == (mimic ? "" : "call 1234ABCD 00000000 1\n");
}
} // namespace

TEST(boot_diagnostic_v1_real_fatal_without_game) {
    const std::string on = "SF3_BOOT_DIAGNOSTIC_V1=1";
    const std::string run = "SF3_BOOT_RUN_ID=0123456789abcdef0123456789ABCDEF";
    const std::string binding = "SF3_BOOT_BINDING_ID=" + std::string(64, 'B');
    const std::string event =
        "SF3_BOOT_DIAGNOSTIC_EVENT {\"schema\":\"sf3-boot-diagnostic-event/v1\","
        "\"run_id\":\"0123456789abcdef0123456789ABCDEF\",\"binding_id\":\"" + std::string(64, 'B') +
        "\",\"status\":\"INCOMPLETE\",\"reason\":\"IDENTITY_UNPROVEN\",\"event_seq\":null,"
        "\"partition\":{\"D\":null,\"S\":null,\"K\":null,\"U\":null},\"evidence_ref\":null}\n";
    std::string baseline, actual;
    CHECK_EQ(capture({}, baseline), true);
    CHECK_EQ(baseline.starts_with("[   0.000 FATAL] call to 1234ABCD, not an entry of an active module (from pr 00000000)\n"), true);
    CHECK_EQ(baseline.find("SF3_BOOT_DIAGNOSTIC_EVENT") == std::string::npos, true);
    CHECK_EQ(capture({on, run, binding}, actual), true);
    CHECK_EQ(actual == event + baseline, true);
    CHECK_EQ(capture({on, run, binding}, actual, true), true);
    CHECK_EQ(actual == baseline, true);
    for (const auto& env : std::vector<std::vector<std::string>>{
             {run, binding}, {on + "0", run, binding}, {on, binding}, {on, run},
             {on, run.substr(0, run.size() - 1), binding},
             {on, run + "0", binding}, {on, run, binding.substr(0, binding.size() - 1) + "G"},
             {on, run, binding + "0"}}) {
        CHECK_EQ(capture(env, actual), true);
        CHECK_EQ(actual == baseline, true);
    }
}
#endif
