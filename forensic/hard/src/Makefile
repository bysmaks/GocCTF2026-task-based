ARCH ?= $(shell uname -m)
BUILD_DIR := build
VMLINUX := $(BUILD_DIR)/vmlinux.h
BPF_SRC := challenge/ebpf/ghostwatch.bpf.c
BPF_OBJ := $(BUILD_DIR)/ghostwatch.bpf.o
USER_SRC := challenge/user/archive_worker.c
USER_BIN := $(BUILD_DIR)/archive-worker
FLAG_HDR := challenge/include/flag_blob.h

CLANG ?= clang
CC ?= cc
BPFTOOL ?= bpftool

ifeq ($(ARCH),aarch64)
TARGET_ARCH := arm64
else ifeq ($(ARCH),arm64)
TARGET_ARCH := arm64
else ifeq ($(ARCH),x86_64)
TARGET_ARCH := x86
else
$(error Unsupported architecture $(ARCH))
endif

.PHONY: all clean generate

all: $(BPF_OBJ) $(USER_BIN)

generate:
	python3 scripts/render_flag_blob.py --flag 'TBQ{replace_me}' --key 'ghost-in-the-ring' --out $(FLAG_HDR)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(VMLINUX): | $(BUILD_DIR)
	$(BPFTOOL) btf dump file /sys/kernel/btf/vmlinux format c > $(VMLINUX)

$(BPF_OBJ): $(BPF_SRC) $(VMLINUX) $(FLAG_HDR)
	$(CLANG) -g -O2 -target bpf -D__TARGET_ARCH_$(TARGET_ARCH) -I$(BUILD_DIR) -Ichallenge/include -c $(BPF_SRC) -o $(BPF_OBJ)

$(USER_BIN): $(USER_SRC) $(FLAG_HDR) | $(BUILD_DIR)
	$(CC) -O2 -Wall -Wextra -Ichallenge/include $(USER_SRC) -o $(USER_BIN)

clean:
	rm -rf $(BUILD_DIR)
