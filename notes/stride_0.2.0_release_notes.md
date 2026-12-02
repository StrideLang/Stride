# Stride 0.2.0 Release Notes

Below is an overview of the key language, compiler, embedded hardware, component ecosystem, and toolchain improvements introduced in this release.

---

## 1. Embedded Platforms, Hardware Families & Data-Driven Clock Trees

* **STM32 Platform Support (STM32F4, STM32F7 & STM32G0):** Introduced a unified STM32 framework with data-driven RCC clock-tree evaluation and startup planning (`ClockTree.stride` and `clockSequence`), board-defined UART console initialization, hard-float ABI (`FloatABI::Hard` / `eabihf`) for Cortex-M4/M7, and full support for **STM32F4-DISCO**, **STM32F746G-DISCO**, **NUCLEO-G0B1RE**, and **SaturnM7** (alongside the renamed `SaturnM7Cpp` system).
* **Raspberry Pi Pico & Pico 2 (RP2040 / RP2350):** Added native LLVM firmware generation, GPIO pin function selection, PIO encoder support, and integrated `picotool` and SWD flashing.
* **AVR Expansion & Serial Strings:** Added **Arduino Mega 2560** (`ATmega2560`, `AVR6` core) with wide pin tables, guarded AVR GPIO writes, Timer1 interrupt domain, `INT0`/`INT1` and `PCINT` interrupt sources, and AVR `String` / `Print` / `PrintLn` serial support.
* **Portable GPIO & Hardware Organization:** Reorganized hardware definitions under `hardware/<family>/` with portable pin/GPIO vocabularies, standard domains, project-local board discovery, framework support levels and caution-pin warnings, and compile-time resource claim validation (peripherals, GPIO, PIO, and ISR resources).
* **Cross-Board `PortableBlink` Example:** Unified `PortableBlink` across AVR (Uno, Mega 2560), Pico/Pico 2, STM32 (F4-DISCO, F746G-DISCO), and SaturnM7.

---

## 2. Interrupt-Driven Event Domains & Multidomain Modules

* **First-Class Event Domains (`eventDomain`):** Added schema, compiler lowering, and board header generation for hardware interrupt-driven domains across AVR (including shared-vector ISR dispatch) and Pico, with port `interruptVector` inheritance, automatic GPIO interrupt setup, ISR trigger validation, and ISR-safe shared variables.
* **Multidomain Modules & Persistent State Promotion:** Added full support for multidomain modules, automatically promoting cross-domain internal module entities to persistent state, enforcing domain-only API calls for multidomain and `ResetDomain` modules, supporting literal parameter reset semantics, and eliding unused parent-ticked subdomains.

---

## 3. Language, Type System, Diagnostics & Runtime State

* **Namespaces, Hardware Addresses & Conditional Systems:** Added root-qualified identifier syntax (`::`), single canonical namespace enforcement, memory-mapped declaration addresses (`@ 0x...`), `@with` conditional guards on `use` system declarations, and enumerations via `typeClass` of constants.
* **Schema-Typed Member Access & Compile-Time Checks:** Member accesses are now typed directly from schemas (emitting `UncheckedMemberType` warnings when untyped). Added `compileCheck` compile-time assertions (powering a compile-time timer solver), transitive directory imports with cycle protection, and improved integer widening, unsigned comparison, and `Select` variant resolution.
* **Strict String Safety, Status Propagation & State Layouts:** Added `--strict` mode to turn potentially truncating `String` writes into compile errors, tightened `Format` bounds, propagated domain status codes from nested module calls with debug status logging, aligned domain state to the target core's `cacheLine`, and emitted `<firmware>.layout.json` files for inspecting raw target state.

---

## 4. External Component Ecosystem & Virtual Environments

* **Component Management (`stride component`):** Introduced `Component.stride` manifests, component registry and index resolution, cryptographic integrity checks, security driver flags, and the `stride component` CLI (`list`, `search`, `install`, `add`, `uninstall`, `outdated`, `pin`, `prune`, `update`, `check`, `init`, `pack`, `verify`), along with the component authoring guide (`creating_components.md`).
* **Virtual Stride Environments (`stride env`):** Added isolated environment management via `stride env create`, `activate`, `deactivate`, `status`, and `run`.

---

## 5. Unified CLI, Pluggable Flashers & Packaging

* **Unified Build, Flash & Device Discovery:** Streamlined board deployment with `stride flash` as the single flashing entry point (**breaking change**: alternate flash paths removed), added `stride run`, `stride devices` (with connected serial port and board probing), and `stride debug-config`.
* **Data-Driven Pluggable Flashers:** Flashers are now declared as typed hardware entries (`commandFlasher` and a unified OpenOCD flash path driven directly by board metadata).
* **Installer, Build System & Ecosystem Updates:** Added the AGPLv3 (BSD-3 based) license agreement to CPack installers, updated CMake and Bazel (`rules_stride` `0.2.0`) build rules, and removed the deprecated legacy standalone `editor` (`StrideIDE`) entry in favor of the official VS Code extension (`vscode-stride-lang`).
