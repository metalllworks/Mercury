# Mercury

Mercury 1 "Trident" is a desktop operating system built on Debian: its own shell, setup, installer, boot loader and apps. Part of the [Mercury Project](https://mercprojects.github.io).

This is the public source of Mercury Home.

## What's here

| Path | What it is |
|---|---|
| `trident/` | The desktop: shell, setup (OOBE), greeter, settings and built-in apps |
| `mercury/` | The Mercury command language and system commands |
| `installer/` | The installer, including side-by-side installs next to Windows |
| `merloader/` | Merloader, the UEFI boot menu |
| `hermes/` | Kernel configuration and integration |
| `rootfs/` | Files laid over the base system |
| `build/` | Scripts that build the kernel, root filesystem and ISO |
| `tests/` | Installer, setup and desktop tests, plus QEMU helpers |
| `setup-media/` | Mercury Setup for Windows, macOS and Linux |
| `assets/` | Wallpapers, icons, sounds and fonts |

## Installing

Mercury Setup installs Mercury on a drive of its own, or makes a Mercury USB, from the system you already have:

| From | Setup |
|---|---|
| Windows | `Mercury Setup.exe` |
| macOS | `Mercury Setup - macOS.dmg` |
| Linux | `Install Mercury - Linux.deb` or `.flatpak` |

All of them are on the Mercury ISO and are built by `build/15-setup-media.sh` from `setup-media/`.

## Building

The build runs on Debian 13 as root:

```bash
sudo bash build/00-deps.sh
sudo bash build/10-kernel.sh
sudo bash build/20-merloader-drivers.sh
sudo bash build/30-rootfs.sh
sudo bash build/40-overlay.sh
sudo bash build/50-iso.sh
```

The ISO lands in `out/`. Test it in QEMU with the helpers in `tests/qemu/`.

`trident/trident/orange.png` and `mercury/mercury/orange.png` are required. Mercury will not start without them.

## License

See [LICENSE](LICENSE) and [THIRD-PARTY.md](THIRD-PARTY.md).
