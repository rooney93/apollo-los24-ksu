name: Inspect ksud.h and ksud_integration.c

on:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - name: Inspect ksud
        run: |
          GH="https://github.com"
          git clone -b legacy "${GH}/KernelSU-Next/KernelSU-Next.git" ksu_src
          TARGET_COMMIT=$(git -C ksu_src log --grep="port-dev-fixes" -n 1 --format="%H")
          git -C ksu_src checkout "$TARGET_COMMIT"
          cat ksu_src/kernel/runtime/ksud.h
          echo "=== KSUD_INTEGRATION.C ==="
          cat ksu_src/kernel/runtime/ksud_integration.c
          exit 1
