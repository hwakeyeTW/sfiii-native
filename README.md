# Shining Force III Recomp — Traditional Chinese integration

**Shining Force III Recomp (Shining Force 3 Recomp)** is an experimental native PC static recompilation of Sega Saturn's **Shining Force III**. It supports the original USA Scenario 1 and selected translated editions of Scenarios 1–3 through exact-content disc profiles. The application generates C++ from your own disc's SH-2 code and compiles it locally using bundled tools. The runtime supplies Saturn graphics, sound, storage and other hardware services. This is a static recompilation, rather than a byte-matching source decompilation.

## Fork status

This is an independent development fork of [mattkuhnQAAI/sfiii-native](https://github.com/mattkuhnQAAI/sfiii-native), initially based on upstream v0.9.5 source at commit `336035e90d5497e3557191283503eb8d8cc069a7`. Its goal is to integrate Traditional Chinese localization for Scenarios 1–3 using [ShiningForce3-TC-Patch](https://github.com/Chienlin1014/ShiningForce3-TC-Patch), while preserving existing upstream compatibility and features.

The planned first release targets Traditional Chinese for Scenario 1, which has not yet completed validation. This fork has not published a release. Translation assets, game images and generated game executables are not included; any future integration must respect third-party permissions and keep game-derived files local. The release history, screenshots, downloads and validation evidence below refer to the upstream project, not this fork's own release or test results.

## Upstream release improvements — v0.9.6

- **Widescreen battles.** At 16:10 and 16:9, nearby terrain can fill gaps at the edges during spell and attack targeting or cancellation. Where the game omits geometry, repeated textures or gaps can still appear.
- **Cleaner terrain.** Reduces dark seams and dotted edges on animated floors while retaining sharp sprites and HUD elements. Rebuilding the shared floor and wall material catalog requires verified material from all three scenarios.
- **Optional CRT filter.** **Graphics → CRT filter** offers **Off** (default), **Soft**, **Strong** and **PVM**, independently of render resolution and display scaling.

## Previous improvements — v0.9.5

- **16:10 is the first widescreen option.** It shows more scenery than 4:3 while exposing less terrain draw-in at the sides. The Graphics menu still offers 16:9, and existing aspect-ratio preferences carry over.
- **Floor and wall filtering.** Enable it in the Graphics menu at 2× or higher to smooth supported map textures across Scenarios 1–3. Character sprites and the HUD retain their original sharp sampling. Preparation includes the material fingerprints, so the filter works with original graphics without an optional artwork pack.
- **Runtime fixes from PR #28.** VDP2 line zoom uses unsigned values, backup formatting is transactional, and Windows backup-file replacement is safer.

## Previous improvements — v0.9.4

- **Sharper Windows launcher.** Native system-DPI rendering, higher-contrast panels and text, and clean cover scaling.
- **Cover art in every download.** The four covers are included on Windows, Linux x86-64, and Apple Silicon. Linux and macOS also get clickable scenario covers. The Premium Disc tile remains reserved.
- **Launcher-only update.** Existing v0.9.3 game preparations can be reused on the same computer by selecting the same disc and game-data folder.

## Previous improvements — v0.9.3

- **New Windows launcher.** Scenario cards, a fairy selection cursor, separate save folders, and a dedicated optional graphics row. The Premium Disc card is reserved for future support.
- **Clearer Windows Save Manager.** Separate import and export buttons, direct cartridge/internal memory selection, and a shortcut to open the save folder.
- **Disc compatibility tools.** Windows can compile and boot-test a disc in an isolated folder when its boot and program files match a reviewed mapping. The identification report supports a local Redump DAT. Reviewed profiles can cover images with matching game data and different CD audio fingerprints.
- **Experimental original Japanese Scenario 3.** GS-9203 V1.001 is registered, with local opening-route evidence. Broader gameplay still needs validation.
- **Updated downloads for Windows x64, Linux x86-64, and Apple Silicon.** This release introduced the Windows Save Manager window.

## Previous improvements — v0.9.2

- **Clearer save locations.** Choose and open the folder containing each game's ordinary saves and quick states; changing the folder does not move progress.
- **Widescreen rendering improvements.** The GPU renderer handles more indexed sprites at the edges and improves selected color-composition cases. Game-side object culling and some effects remain limited.
- **One more experimental Scenario 3 translation profile.** A newly patched v25.1 image reached the harbor transition that failed with an earlier damaged image. Its intro and selected routes were exercised; several comparisons against the earlier disc differ and broader gameplay remains unvalidated.

## Previous improvements — v0.9.1

- **More reliable loading and transitions.** Improved Saturn memory mirroring, native returns across overlay calls, and discovery of scene callbacks. CD status replies include the full drive status.
- **Safer saves and state restoration.** Backup memory is flushed before replacement. Native states preserve overlay headers when saved between a load and the first call into the overlay.
- **Less work per frame.** The runtime caches overlay lookups and distributes background composition more evenly across CPU workers. A sound DSP fix also keeps reserved register writes from overwriting delay taps.
- **Seven additional exact disc profiles.** Three Translation Project v25.1 revisions and four default V25+ add-on combinations are registered for experimental use.
- **Updated Windows x64, Linux x86-64, and Apple Silicon builds.** Thanks to [damiantw](https://github.com/damiantw) for the community contributions.

The display options introduced in v0.9.0 remain available, including 9× rendering, four-sample supersampling, five scaling filters, vertex precision, and sharper supported backgrounds. **Use original graphics (AI graphics Off) with 16:9.** Optional AI artwork can misalign or pop in widescreen.

See the [v0.9.2 release notes](https://github.com/mattkuhnQAAI/sfiii-native/releases/tag/v0.9.2), [v0.9.1 notes](docs/release-v0.9.1.md), [community PR review](docs/pr-review-2026-11.md), and [display controls](docs/USAGE.md#display).

## Upstream downloads (reference)

The downloads below are from [upstream **v0.9.6**](https://github.com/mattkuhnQAAI/sfiii-native/releases/tag/v0.9.6), not a Traditional Chinese release. Extract the complete application archive. **Prepare game** uses the bundled tools.

| Platform | Download | Validation scope |
| --- | --- | --- |
| Windows 10/11 x64 | [Windows application ZIP](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.9.6/SFIII-Native-0.9.6-win64.zip) | Upstream checked captured scenes in all three scenarios; route coverage was limited to one Scenario 3 battle. |
| Linux x86-64 | [Linux archive](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.9.6/SFIII-Native-0.9.6-linux-x86_64.tar.gz) | Portable builds use synthetic validation. |
| Apple Silicon macOS 13+ | [Apple Silicon app archive](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.9.6/SFIII-Native-0.9.6-darwin-aarch64.tar.gz) | Portable builds use synthetic validation. The app is ad-hoc signed. |
| Optional Windows graphics builder | [Separate builder ZIP](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/builder-v0.9.3/SFIII-Offline-Graphics-Builder-0.9.3-Windows-x64.zip) | Builds experimental artwork locally from your own discs. In-game artwork checks are strongest in Scenario 2; AI widescreen remains unsupported. |

Checksums and platform validation summaries accompany the release. Builds contain **no disc images, BIOS, extracted assets, generated game programs, artwork packs or saves**. No BIOS is required by this runtime. Complete campaigns and hardware-faithful rendering/audio have not been fully validated.

## Upstream registered game editions

v0.9.3 registers **15 exact-content profiles**, including eight experimental registrations from v0.9.1 and v0.9.2 and one new experimental profile. Disc identification was checked locally for the original six and the new Scenario 3 variant. The existing-edition route results below include earlier releases. v0.9.3 adds local evidence for the original Japanese Scenario 3 edition. A filename or translation-version label alone does not establish compatibility.

| Game and registered edition | Windows evidence |
| --- | --- |
| Scenario 1 — USA MK-81383 V1.001, unpatched | v0.9.1 title and fresh-intro routes; older town/battle/transition checks. Full campaign unvalidated. |
| Scenario 1 — Translation Project v25.1 | v0.9.1 intro, original-save load and fresh-opening routes. Broader gameplay unvalidated. |
| Scenario 2 — Translation Project v24 | v0.9.1 isolated producer checks for its BOOT family. Towns, battles, items/spells and snapshots were exercised on earlier builds; no complete campaign claim. |
| Scenario 2 — v25.1 migrated from the registered v24 image | Experimental exact locally migrated image. v0.9.1 producer-family checks; limited intro/save/transition evidence on earlier builds. This does not establish every v25.1 variant or original-Saturn compatibility. |
| Scenario 2 — supplied V1.003 image, header reports V24 | Exact translation version unverified. Eight v0.9.1 routes include title, town/house, player saves, camera/battlefield and native-state continuations. Local high-resolution performance/audio comparisons also use this image. |
| Scenario 3 — Translation Project v25.1 | v0.9.1 title, recorded dream and fresh ship-introduction routes. Earlier first-battle/priest-interior evidence; broader battles and campaign transfers unvalidated. |
| Scenario 3 — Translation Project v25.1, newly patched source variant | Experimental exact profile. Locally compiled and reached a recorded harbor transition; battle and intro comparisons against the earlier image have differences requiring further investigation. Other patch selections may have different identities. |
| Scenario 2 — Translation Project v25.1 on V1.003 | Experimental exact profile from contributor PR #16. Contributor reports Linux audit/build/boot; this exact disc is unavailable in the maintainer suite. |
| Scenario 2 — Translation Project v25.1 on V2.000 | Experimental exact profile from contributor PR #16, separate from the locally migrated image above. Local gameplay validation unavailable. |
| Scenario 3 — original Japanese GS-9203 V1.001 | Experimental. Local compilation and opening-route checks passed. Full campaign and save transfers remain unvalidated. |
| Scenario 3 — Translation Project v25.1, Redump base | Experimental exact profile from contributor PR #16, separate from the previously supplied image. Local gameplay validation unavailable. |
| V25.1 + V25+ default add-ons — Scenario 1 USA, Scenario 2 V1.003/V2.000, Scenario 3 Redump | Four experimental exact profiles from contributor PR #19. Experimental; another add-on selection produces a different identity and remains unregistered. Maintainer disc/gameplay fixtures unavailable. |
| Premium Disc / unregistered revisions | No profile. Deferred until separately identified and tested. |

The launcher separates original USA Scenario 1, translated Scenario 1, translated Scenario 2 and translated Scenario 3, each with independent game-data paths. Unknown revisions produce a local `unregistered-disc.json` report without replacing progress or builds. Native compilation uses reviewed executable mappings. A Windows compatibility test can use a matching boot and program mapping in an isolated folder. Static compilation, emission, executed routes and hardware fidelity are separate claims.

## Playing and updating

1. Extract the **whole archive** into a new application folder. Open **SFIII Native.exe** on Windows, **SFIII Native** on Linux, or **SFIII Native.app** on Apple Silicon macOS.
2. Choose the scenario, your supported **CUE or CHD**, and a separate writable game-data folder. Keep a CUE's BIN tracks beside it.
3. Click **Prepare game**, wait for automatic local preparation, then **Play**. Keep the application folder: it contains tools used by preparation and save import.
4. For 16:9, leave **AI graphics Off**. Start with 5× and SSAA Off, then increase quality if performance permits.

Before updating to upstream v0.9.6, make an ordinary in-game save and keep the previous application and prepared build. Extract the new application into a separate folder, select the same disc and game-data folder, and click **Prepare game** again. **Native quick states and replay checkpoints are build/disc-specific.** Use the previous build if you still need them.

Controllers include SDL mappings for PlayStation, Xbox and generic devices, plus a binding/test utility for Saturn USB and other pads. The Saturn USB pad has physical local validation; that does not certify every controller model. **F5/F9** save/load native states, **F6** cycles game speed, **F8** captures an issue, **F10** toggles the toolbar, and **F11** toggles fullscreen. Escape opens the menu.

The save manager **imports and exports individual BIN/YSBAK saves** for compatible emulator/Saroo workflows. Internal memory and cartridge memory are separate persistent backup files. Exported ordinary saves can be used with compatible Saroo save editors; native quick states cannot be loaded on a Saturn. Back up progress before importing or switching editions. See [controls, saves and display](docs/USAGE.md).

Platform details: [Windows setup](docs/DESKTOP.md), [Linux/Apple Silicon setup](docs/POSIX.md), [developer source builds](docs/BUILDING.md).

## Optional local AI artwork

The separate Windows builder uses your own Vulkan GPU to generate **Animated / Illustrated / General** artwork from original or translated Scenario 1–3 discs without requiring a native disc profile. Extraction, inference and packaging run locally, with resumable work, cached GPU results and indexed packs. First-run setup downloads verified upstream tools; subsequent processing needs no Codex session, API key or subscription. Full processing can take hours and tens of GB.

World textures, CHR/CHP character frames and supported close-up battle-model textures are included where decoded and matched. Menus/HUD retain original artwork. Unsupported formats, background-plane replacements, seams and complete character/animation/campaign coverage remain unfinished. One Scenario 3 battle-model format remains unsupported. These are precomputed artwork replacements, not DLSS or per-frame AI inference.

When generation finishes, use **Attach packs to game** in the builder or **Optional graphics...** in the Windows launcher and select that exact revision's playable pack report. Keep the output at its current path and restart the game. No full regeneration is required merely to update this renderer. Choose **AI graphics Off** or **Use original graphics** to return to original artwork. For widescreen, use original artwork. [Builder setup and limits](docs/DESKTOP.md#optional-graphics-builder).

## Screenshots

These older Windows captures illustrate actual native rendering and optional artwork. They do not establish new-platform gameplay compatibility or show every v0.9.0 feature. Images are release documentation, not downloadable asset packs.

[![Airo village: Original, Animated, Illustrated and General](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.6.0-preview1/airo-ai-options.png)](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.6.0-preview1/airo-ai-options.png)

[![Battle formation: Original, Animated, Illustrated and General](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.6.0-preview1/battle-ai-options.png)](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.6.0-preview1/battle-ai-options.png)

| Scenario 1 USA title | Scenario 2 translated title |
| --- | --- |
| ![Scenario 1](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.4.0-preview1/screenshot-scenario1-title.png) | ![Scenario 2](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.4.0-preview1/screenshot-scenario2-v24-title.png) |

| 2× rendering | 5× rendering |
| --- | --- |
| ![2x](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.4.0-preview1/screenshot-scenario2-2x.png) | ![5x](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.4.0-preview1/screenshot-scenario2-5x.png) |

![Experimental original-graphics widescreen](https://github.com/mattkuhnQAAI/sfiii-native/releases/download/v0.4.0-preview1/screenshot-scenario2-widescreen-5x.png)

## Upstream status and validation

For v0.9.6, upstream reports Windows captures from Scenarios 1–3 on Vulkan and Direct3D 12 at both widescreen ratios, and ten recorded routes in one Scenario 3 battle. This does not establish full campaign, disc revision or fork Traditional Chinese coverage.

The v0.9.2 Windows candidate passed the six required runtime regressions and compiled-entry emission checks. A fresh packaged preparation of the new Scenario 3 image passed recorded title and harbor routes. An expanded comparison against the earlier Scenario 3 image reached the tested routes, but several battle and intro frame or video-memory comparisons differed and are not counted as passing comparisons. The GPU regression suite passed **223 shader cases** locally on Vulkan.

Earlier v0.9.1 validation covered 16 external gameplay routes across four locally installed editions. Its Scenario 2 performance test measured about **59.7–59.8 fields/sec** at 9× with SSAA and vertex precision on one recorded route, with no measured audio shortages. Those earlier results are not a universal performance guarantee or validation of the full game or every sound path.

Source tests, static module findings, native-state coverage and hardware-model fidelity remain separate. Unvisited indirect targets, scenes, spells and transitions remain unvalidated. Linux and Apple Silicon packages receive native compilation, invented-data CPU/storage/CHD/UI/state tests and shader tests when a usable runner GPU is available. Missing GPU/physical-device/game fixtures are reported as unavailable, not passing gameplay validation. No game data is uploaded to CI.

Remaining limits include earlier camera-angle/object-transform quantization, complex coefficient/window/background paths, incomplete game-side widescreen culling, optional AI widescreen alignment, high-resolution capture hiccups and full-campaign validation. Resolution stays selected; sustained rendering overload can exceed the available performance. [Development details](docs/DEVELOPMENT.md) and [previous release evidence](docs/release-v0.8.0.md).

## Upstream development priorities

Priorities are faithful gameplay, graphics, audio and reliable saves: expand towns/battles/menu/spell/transition coverage; improve remaining camera/background/widescreen paths; validate more save transfers and snapshot positions; and register additional exact disc editions. Premium Disc remains deferred. Broader artwork extraction/matching and platform gameplay checks need separate validation. No completion dates or universal compatibility guarantees are implied.

## Credits and licensing

This fork builds on [SFIII Native](https://github.com/mattkuhnQAAI/sfiii-native) by its original contributors. For upstream development and support information, see the upstream repository. The planned Traditional Chinese integration acknowledges the translation and patch contributors credited by [ShiningForce3-TC-Patch](https://github.com/Chienlin1014/ShiningForce3-TC-Patch); no permission to redistribute its resources is implied.

Built on [saturn-recomp](https://github.com/callumjenkins/saturn-recomp), derived from [saturnkit](https://github.com/vs-sr-dev/saturnkit). SFIII format/module research uses [SF3Tools](https://github.com/Synival/sf3tools). Controller mappings use [SDL_GameControllerDB](https://github.com/mdqinc/SDL_GameControllerDB); rendering and input use [SDL3](https://github.com/libsdl-org/SDL).

Project source is [MIT licensed](LICENSE); third-party code retains its notices. See [THIRD_PARTY.md](THIRD_PARTY.md). Shining Force III and Sega Saturn belong to their respective rights holders. This unofficial project grants no permission to redistribute game content.
