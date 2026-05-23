#ifndef GHOSTWATCH_FLAG_BLOB_H
#define GHOSTWATCH_FLAG_BLOB_H

#define GHOSTWATCH_FLAG_LEN 38
#define GHOSTWATCH_KEY_LEN 17
#define GHOSTWATCH_CHUNK_COUNT 5

static const char GHOSTWATCH_TRIGGER_PATH[] = "/opt/challenge/.cache/.trigger";
static const char GHOSTWATCH_KEY[] = "ghost-in-the-ring";
#define GHOSTWATCH_CHUNK_0 0x0c0c5612070c0700ULL
#define GHOSTWATCH_CHUNK_1 0x311a024c0837125dULL
#define GHOSTWATCH_CHUNK_2 0x3648021a031c1208ULL
#define GHOSTWATCH_CHUNK_3 0x361648110d18480aULL
#define GHOSTWATCH_CHUNK_4 0x00000e1c0b021f0bULL

#define GHOSTWATCH_UPDATE_FLAG_CHUNKS(map_name) do { \
    __u32 key_0 = 0; __u64 value_0 = 0x0c0c5612070c0700ULL; bpf_map_update_elem(&(map_name), &key_0, &value_0, BPF_ANY); \
    __u32 key_1 = 1; __u64 value_1 = 0x311a024c0837125dULL; bpf_map_update_elem(&(map_name), &key_1, &value_1, BPF_ANY); \
    __u32 key_2 = 2; __u64 value_2 = 0x3648021a031c1208ULL; bpf_map_update_elem(&(map_name), &key_2, &value_2, BPF_ANY); \
    __u32 key_3 = 3; __u64 value_3 = 0x361648110d18480aULL; bpf_map_update_elem(&(map_name), &key_3, &value_3, BPF_ANY); \
    __u32 key_4 = 4; __u64 value_4 = 0x00000e1c0b021f0bULL; bpf_map_update_elem(&(map_name), &key_4, &value_4, BPF_ANY); \
} while (0)

#endif
