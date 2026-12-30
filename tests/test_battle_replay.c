#include "../src/battle_replay.c"
#include <assert.h>

static unsigned fixture(unsigned char data[512], const char *tag) {
    const unsigned char payload[] = {1, 2, 3};
    unsigned long packed = 450;
    size_t tag_length = strlen(tag);
    size_t offset = 16 + tag_length;
    assert(compress(data + offset, &packed, payload, sizeof(payload)) == Z_OK);
    memcpy(data, "Noruto\0", 7);
    data[7] = tag_length;
    memcpy(data + 8, tag, tag_length);
    double size = (double)packed;
    uint64_t header;
    memcpy(&header, &size, sizeof(header));
    for (unsigned i = 0; i < 8; i++) data[8 + data[7] + i] = (unsigned char)(header >> (56 - i * 8));
    return (unsigned)(offset + packed);
}

int main(void) {
    unsigned char data[512];
    char version[64];
    unsigned length = fixture(data, "NONE");
    assert(fl_replay_version(data, length, version) && !strcmp(version, "NONE"));
    length = fixture(data, "NarutoBeta11.40Build301");
    assert(fl_replay_version(data, length, version) && !strcmp(version, "NarutoBeta11.40Build301"));
    assert(!fl_replay_version(data, length - 1, version));
    data[8] = '/';
    assert(!fl_replay_version(data, length, version));
    data[8] = 'N';
    data[length - 1] ^= 1;
    assert(!fl_replay_version(data, length, version));
    data[length - 1] ^= 1;

    wchar_t base[MAX_PATH], profile[MAX_PATH], path[MAX_PATH], digest[65], folder[MAX_PATH];
    assert(GetTempPathW(MAX_PATH, base));
    assert(GetTempFileNameW(base, L"flr", 0, profile));
    assert(DeleteFileW(profile) && CreateDirectoryW(profile, NULL));
    fl_replay_init(profile);
    FLReplayCapture capture = {.frame = 82, .waiting = 1};
    wchar_t packet[1280];
    swprintf(packet, ARRAYSIZE(packet), L"offer 7 %u", length);
    accept_reply(&capture, packet, profile, NULL);
    assert(capture.length == length && capture.sequence == 7);
    capture.waiting = 1;
    wcscpy(packet, L"data 0 ");
    size_t prefix = wcslen(packet);
    for (unsigned i = 0; i < length; i++) swprintf(packet + prefix + i * 2, 3, L"%02x", data[i]);
    accept_reply(&capture, packet, profile, NULL);
    assert(capture.saved == 7 && capture.preferred_frame == 82);
    assert(!capture.bytes && !capture.waiting);
    DWORD error = 0;
    assert(store_record(profile, data, length, &error) == FL_REPLAY_SAVED); /* identical data uses the same filename */
    assert(store_record(profile, data, length - 1, &error) == FL_REPLAY_INVALID);
    assert(fl_replay_folder(profile, folder, &error));
    assert(fingerprint(data, length, digest));
    assert(swprintf(path, MAX_PATH, L"%ls\\%ls.nbr", folder, digest) > 0);
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    assert(file != INVALID_HANDLE_VALUE);
    unsigned char stored[512];
    DWORD count;
    assert(ReadFile(file, stored, sizeof(stored), &count, NULL) && count == length && !memcmp(stored, data, length));
    CloseHandle(file);
    assert(DeleteFileW(path));
    assert(RemoveDirectoryW(folder));
    file = CreateFileW(folder, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    assert(file != INVALID_HANDLE_VALUE && CloseHandle(file));
    assert(store_record(profile, data, length, &error) == FL_REPLAY_DISK && error == ERROR_DIRECTORY);
    assert(DeleteFileW(folder));
    fl_replay_directory(folder);
    assert(RemoveDirectoryW(folder));

    wchar_t chosen[MAX_PATH];
    swprintf(chosen, ARRAYSIZE(chosen), L"%ls\\custom", profile);
    assert(CreateDirectoryW(chosen, NULL));
    assert(fl_replay_set_directory(chosen, &error));
    assert(store_record(profile, data, length, &error) == FL_REPLAY_SAVED);
    fl_replay_init(profile);
    fl_replay_directory(folder);
    assert(!wcscmp(folder, chosen) && fl_replay_folder(profile, folder, &error));
    assert(swprintf(path, ARRAYSIZE(path), L"%ls\\%ls.nbr", folder, digest) > 0);
    assert(DeleteFileW(path) && RemoveDirectoryW(folder) && RemoveDirectoryW(chosen));
    assert(swprintf(path, ARRAYSIZE(path), L"%ls\\preferences.ini", profile) > 0);
    assert(DeleteFileW(path) && RemoveDirectoryW(profile));
    puts("PASS replay headers, bounded zlib, capture messages, data and disk error distinction, deduplication");
    return 0;
}
