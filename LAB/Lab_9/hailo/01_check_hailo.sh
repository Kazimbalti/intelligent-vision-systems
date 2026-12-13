#!/usr/bin/env bash
# Lab 9 · Station A · step 0: is the Hailo NPU installed and visible?
# Run on the Raspberry Pi 5:   bash 01_check_hailo.sh
# Install first (Raspberry Pi docs, "AI HAT+ / AI Kit"):
#   sudo apt update && sudo apt full-upgrade -y
#   sudo apt install -y hailo-all          # Hailo-8 / Hailo-8L (AI Kit, AI HAT+ 13/26 TOPS)
#   sudo apt install -y hailo-h10-all      # Hailo-10H (AI HAT+ 2)
#   sudo reboot
set -u
echo "== Raspberry Pi model";      tr -d '\0' < /proc/device-tree/model; echo
echo "== OS";                      grep PRETTY_NAME /etc/os-release
echo "== kernel";                  uname -r
echo "== PCIe devices (look for 'Hailo')"; lspci | grep -i hailo || echo "!! no Hailo on PCIe: check the ribbon cable, reseat the HAT, full-upgrade"
echo "== driver";                  lsmod | grep -i hailo || echo "!! hailo_pci module not loaded (reboot after installing hailo-all)"
echo "== packages";                dpkg -l | grep -E "hailo|rpicam-apps" | awk '{print $2, $3}'
echo "== chip identity (architecture HAILO8L / HAILO8 / HAILO10H)"
hailortcli fw-control identify || echo "!! hailortcli failed"
echo "== bundled models";          ls /usr/share/hailo-models/ 2>/dev/null || echo "!! /usr/share/hailo-models missing"
echo "== camera";                  rpicam-hello --list-cameras 2>&1 | head -5
echo "== temperature";             vcgencmd measure_temp
echo
echo "Done when: lspci shows Hailo, identify prints the architecture, and a camera is listed."
echo "Write the architecture into your log: it decides which .hef files you may use (_h8l vs _h8)."
