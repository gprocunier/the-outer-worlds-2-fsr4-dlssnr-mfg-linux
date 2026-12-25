# Third-party material and tested versions

This is a noncommercial technical report. The Outer Worlds 2 © Microsoft Corporation. This independent Linux graphics report was created under Microsoft's [Game Content Usage Rules](https://www.xbox.com/en-US/developers/rules) using assets from The Outer Worlds 2. Microsoft does not endorse this report and has no affiliation with it.

The screenshots show the game, mod interfaces and diagnostic overlays captured during the tests. All game art, marks and third-party interfaces belong to their respective owners. The screenshots are included for visual comparison. No game content was extracted to create them.

## Component references

- [The Outer Worlds 2 on Steam](https://store.steampowered.com/app/1449110/) supplied the game and its Streamline integration.
- [DLSSNR-AMD v0.1.1-alpha-hotfix](https://gitlab.com/mochizuki0323/DLSSNR-AMD/-/releases/v0.1.1-alpha-hotfix) supplied the Linux Vulkan x86_64 package and [model extraction tools](https://gitlab.com/mochizuki0323/DLSSNR-AMD/-/tree/94190508acf079c8aa330c7bd2d778fdc0ca24b9/linux/package/model-tools). The 310.9.16 model source was verified against the upstream DLL digest. The public kit requires a user-supplied source. The DLL is read as data during staging.
- [OptiScaler source at a1e0e193](https://github.com/optiscaler/OptiScaler/tree/a1e0e19335c1da2366d12ee2fdb9276daec7d080) corresponds to the host bundled with that Linux release. Its release text identifies the 20261127 nightly. The host provided AMD FidelityFX 4.1.2.
- [OptiPatcher](https://github.com/optiscaler/OptiPatcher/tree/4acc9a65a67d71c36c54a738682b0fcab8b73340) was reviewed against its [rolling ASI](https://github.com/optiscaler/OptiPatcher/releases/tag/rolling). Rolling downloads can change.
- [Artur's DLSS Enabler](https://github.com/artur-graniszewski/DLSS-Enabler) and its [implementation](https://github.com/artur-graniszewski/dlss-enabler-main/tree/62d32511805396d284bf5d60478f964d0ba8d228) provide the generation backend. The December 19 test used the 4.9.0.15 headless payload. A byte match against the version.dll member of a [third-party stable archive](https://github.com/Optiscaler-Client/OptiScaler-DlssEnabler/releases/tag/v4.9.0.15) was verified. That match identifies the bytes. It does not establish the publisher's identity.
- The December 22 update used a privately supplied 4.11.0.25 TRUNK archive containing a single x86-64 `version.dll`. Its reported file and product versions matched. The unsigned DLL exposed the same 688 exports as the earlier payload, including the 11 D3D12 DLSS-G exports. These checks and the hashes below identify the test artifact. There was no independent publisher authentication. The linked older source does not establish TRUNK behavior.
- The December 24 test used a privately supplied 4.11.0.26 TRUNK ZIP. It contained a single unsigned x86-64 DLL. File and product versions read 4.11.0.26. All 688 export names and ordinals matched 4.11.0.25. This establishes compatibility at the export table and identifies the tested bytes. The publisher could not be independently authenticated. No executable files or neural weights are distributed here.
- The later [4.11.0.40 TRUNK test](TRUNK40.md) used a privately supplied ZIP with a single 38,833,664-byte `version.dll`. The x86-64 file and product versions both read 4.11.0.40. All 688 exported name and ordinal pairs matched .26. The file had no embedded signature. These checks identify the tested bytes. They do not authenticate the publisher. The tests used the headless path in an isolated game copy. Only the private provider DLL changed between matched builds.
- The [December 25 comparison](PACING.md) tested one privately supplied experimental 4.11.0.41 sample in isolation. The file and product versions agreed. The 38,872,576-byte DLL had no embedded signature. Its 688 exported names and ordinals matched .40. The digest identifies this sample only. The installer does not accept this build.
- The pacing study used GE-Proton11-17 with a vkd3d-proton build identifying itself as `16ff748bd71a866+`. The [upstream application rules](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/device_workarounds.c#L353-L393) and [GE patches](https://github.com/GloriousEggroll/proton-ge-custom/tree/GE-Proton11-17/patches/vkd3d-proton) provide implementation context. The results use observed runtime options and counters.
- The [Linux kernel DRM client statistics reference](https://docs.kernel.org/gpu/drm-usage-stats.html) defines resident, total and shared memory and the client identifiers used for the memory checks.
- [GE-Proton](https://github.com/GloriousEggroll/proton-ge-custom), [VKD3D-Proton](https://github.com/HansKristian-Work/vkd3d-proton) and [Mesa RADV](https://docs.mesa3d.org/drivers/radv.html) supplied the compatibility and Vulkan layers.
- [Cyberpunk 2077 FSR4 + MFG on Linux](https://github.com/gprocunier/cyberpunk-2077-fsr4-mfg-linux/tree/a89dfb3833e520d01b6031bb6b4754d42a55f236) provided the engineering precedent for backups, staged installation and evidence checks.

## Recorded SHA-256 digests

| Input or deployed file | SHA-256 |
| --- | --- |
| Linux Vulkan hotfix archive | `d68af89d679b77299e7554256717c7a66b256a7e439983c9b2631f5022764b13` |
| 310.9.16 model source DLL | `2bc19bc09a7b89dd44f73e2ac0108fcc586e2154bdd0830f242f4f040e28789f` |
| CC_SMALL_FP8_OPTIMIZED.bin | `af5190597f1b5765d19b5d5881e23d3727ba0e0e2a0217d84778d90b932ac4f4` |
| dxgi.dll | `233dc14e359d48aee3c4f1a71434a23d2b46e80440535e58e53a9d891df03a6c` |
| dlssnr-amd.asi | `7ddfe880e02ada2477f5de0802ba76c9d0844219bd523a04bd64fbcbc4d16ab5` |
| amd_fidelityfx_upscaler_dx12.dll | `aad4fccccb29084a655f9a4f9f613bd22c8c03fb4a0f8840148cc6543b4ccace` |
| OptiPatcher.asi | `c8fc02b5d0a43cb1c7701d207127b8d303d802b8a3e0c0b4e8e12158233dbd90` |
| Enabler 4.9.0.15 stable ZIP | `6ff1ff8fab240557cbee48a7ae67e08264d42b435b3b0bd24bcdea9903ade9f7` |
| Enabler 4.9.0.15 payload | `f131734e9bf1fd191a9f60fad54231cd88e45ada3c957bd02c8763f8e9ad4440` |
| Experimental 4.11.0.41 payload | `9b30d0b8800e35cfb3861a66de820cb855b47724bbb807fc205c4e0536dda9c2` |
| Enabler 4.11.0.40 TRUNK ZIP | `e7f623ddeb964321b16ab1480fbca07093f5246b438d2fdcfa468a040676094b` |
| Enabler 4.11.0.40 payload | `7ca4c024566f292243ba0006da63176cd88063ef6ef887e7ee92ef6d8815a0e2` |
| Enabler 4.11.0.26 TRUNK ZIP | `b93b4055726355ce6e4c07a57c91ab6daaf092796175d7031c1d9db7fbc0c14c` |
| Enabler 4.11.0.26 payload | `100bc6f0310567e2e6b79361cc4f748686a4a6d23d85a2be926a9f30caa69f77` |
| Enabler 4.11.0.25 TRUNK ZIP | `8e12fb533a2990a1d3ab83a06d74a4566d8e2da020602f9c6c3f9c7570918101` |
| Enabler 4.11.0.25 payload | `1ba81a0922e11629217ce04caaca62d9148e84a8615d2d861dfb95c3fa623dfe` |

The [Enabler log archive](ENABLER_LOGS.md) contains only reviewed, redacted startup text and its index. The operator supplies licensed inputs separately. This project contains no game installation, vendor DLLs, ASIs, shader binaries, weights, save files, private Steam manifests, Proton prefix or raw application logs. Publishing a checksum confers no rights to the identified material.
