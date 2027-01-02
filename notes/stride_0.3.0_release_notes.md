# Stride 0.3.0 Release Notes

Stride 0.3.0 makes the desktop a full target, with standalone applications, libraries and real-time audio. It adds sequencers and portable I2C, works out clock settings for you, and makes programs safer by default with array bounds checks and capped loops.

Some existing programs will need changes. Read **Upgrading from 0.2.0** first.

---

## Upgrading from 0.2.0

| What changed | What to do |
| :--- | :--- |
| The `JIT`, `DesktopAudio` and `DesktopFunctions` systems are gone, along with the C++-template `Cpp`, `RtAudio` and `DesktopTemplate` frameworks. | Write `use Desktop version 1.0`. Audio is part of `Desktop`. |
| `Select` takes its condition as the main input. | Change `A >> Select(condition: Cond whenOn: B)` to `Cond >> Select(whenOn: B whenOff: A)`. |
| Backslashes in strings now start an escape sequence, and an unknown escape is an error. | Write `\\`, or use a raw string: `r"C:\path"`. |
| Lowercase words are no longer values. | Write `type: Real`, not `type: real`. |
| `and`, `or`, `not` and `streamRate` are no longer keywords. | Use `&&`, <code>&#124;&#124;</code> and `!`. |
| Streams run in exactly the order in which they are written. In 0.2.0 the compiler could move them, even a writer above an earlier stream that read the same entity. | Check feedback paths with `stridec --warn-order`, and mark intended previous-tick reads with `.previous`. |
| A loop that only `terminateWhen` can end stops after 65536 iterations. | Set `maxIterations` if the loop needs more. |
| The functions in generated C headers have new signatures: `<Domain>_init()` and `<Domain>_reset()` take no arguments, `<Domain>_process()` takes only the domain's inputs and outputs, and all of them return a status. | Update the C code that calls them and rebuild it with the new header. |
| Mistakes that used to compile are now errors: constant array indices out of range, undeclared port entities, call properties left out when they have no default, and arrays shared between domains on different threads. | Fix the reported line. |

---

## 1. Desktop Applications, Libraries & Audio

* **Standalone projects:** `stride build` writes a CMake project for a desktop program, which builds without Stride installed. `stride run` builds and runs it, or uses the JIT when CMake isn't available. `--library` makes a static library instead of an application.
* **Only what you use:** Loop, timer and audio domains bring their own drivers and native libraries. RtAudio is downloaded only for programs that use audio.
* **Audio blocks:** `PlatformAudioBlockDomain` runs once per block of audio, and `PlatformAudioDomain` runs once per frame inside it.
* **Control while running:** `DomainStop`, `DomainStart`, `DomainConfigure` and `DomainStatus` stop, restart, reconfigure and inspect a domain from Stride code.
* **Settings in the program:** `domainSettings` gives a domain its starting settings, such as the audio buffer size. The `FlushDenormals` option keeps filters fast when their input falls silent.

  ```stride
  domainSettings AudioSettings {
      domain: PlatformAudioDomain
      options: [
          FlushDenormals,
          configurationValue { option: _AudioBufferSize value: 512 }
      ]
  }
  ```

---

## 2. Language

* **Sequencers:** The new `sequencer` entity plays timed events from tables, for MIDI notes, LED patterns or motion profiles. It supports delta or absolute times, looping without drift, chords and external clocks.
* **Explicit state:** `X.previous` reads the value from the previous tick, and `persistent: on` keeps a value between ticks.

  ```stride
  Count.previous + 1 >> Count;
  ```

* **Strings:** String literals support C-style escapes, and `r"..."` raw strings leave backslashes as they are.
* **Loops:** `maxIterations` caps any loop, and `onTermination` fires a trigger when the loop ends.
* **Conditional lists:** `@with(...) { ... }` can enclose items inside `entities:` and `streams:` lists.
* **Lists and whole arrays in streams:** `[A, B] >> [B, A]` swaps two values, `X >> AudioOut` writes to every channel, and `A >> F() >> B` calls `F` for each element.
* **Calls inside expressions:** Calls and hardware inputs work inside expressions, lists and properties, as in `Oscillator() * 0.2 >> AudioOut[0];`.

---

## 3. Safety & Diagnostics

* **Array bounds checks:** Indices known only at run time are checked, including in reactions, loops and arrays passed through ports. An out-of-range read gives 0, `off` or an empty string, an out-of-range write is skipped, and the domain's status records it. `--no-bounds-check` removes the checks.
* **Predictable order:** Streams run from top to bottom as written, so prints, random numbers and hardware access happen in that order too. `stridec --show-order` prints what each stream reads and writes. `--warn-order` reports reads of the previous tick's value, overwritten writes, and surprises between reactions, state machines and rates, and suggests a fix where a stream can safely move.
* **Failures are no longer silent:** Code that the compiler can't generate now stops the build with an error. Some of it used to be left out of the program.
* **Conflicting hardware use:** Resources can exclude one another. For example, sending both text and raw bytes on one serial port is an error.
* **Clearer errors:** Errors inside library modules name the call in your program that led to them.

---

## 4. Embedded Hardware

* **Portable I2C:** Buses and devices are declared in the hardware file, so the same program can run on different boards. The `PortableI2c` example reads an MPU-6050 sensor on the STM32F4DISCOVERY, STM32F746G-DISCO and Arduino Uno.
* **Clock settings worked out for you:** Ask for the frequencies you need with `clockRequests`, and the build finds settings that meet them. Use `ClockTree::FastestFrequency` for the fastest clock the chip allows.
* **Clock checks:** The build takes supply voltage, power levels, flash wait states, crystal accuracy and peripheral needs into account. An I2C speed that a board can't reach from its clock stops the build. `PlatformClocks::<Node>` gives your program each clock's frequency, and `stride build -v` prints the chosen settings.
* **AVR clocks:** The clock prescaler is set at start-up. With an ISP programmer, `stride flash` reads the clock fuses and refuses to write a program built for a different clock source. It never changes fuses.
* **For hardware file authors:** `stride check-registers` compares clock registers with the vendor's register files, and `stride devicegen` generates device files from them. A new chip or I2C controller needs no compiler changes: `debugId` in the device file tells debug probes how to recognize the chip, and a driver is found by the name of the controller's `ip`.

---

## 5. Command Line & C Interface

* **Serial monitor:** `stride run` shows a board's serial output after flashing. Use `--no-monitor` to turn this off, or `stride flash --monitor` to turn it on when flashing. `--baud` sets the speed.
* **Board check:** Before flashing, Stride checks that the connected board is the one the program was built for. `--no-board-check` skips this.
* **Calling Stride from C:** The functions in the generated header now work from C. In 0.2.0 their declarations didn't match the compiled code. The object holds the domain's state, and a header that doesn't match its object won't link. See `doc/c_interface.md` in `stridelang`.
* **Embedding untrusted programs:** Applications that embed the JIT can restrict a program to the host functions they register.

---

## 6. Performance & Reproducible Builds

* **Faster compilation of large programs:** In our tests, a program with 100 modules compiled about 25% faster than in 0.2.0, and one with 200 modules about 40% faster. Very large programs that crashed the 0.2.0 compiler on Windows now compile. Small programs take about 10% longer, a few hundredths of a second, because the standard library has grown.
* **Better optimized code:** The optimizer now uses the target processor's cost model, so suitable loops are vectorized. Arduino libraries are compiled for their own processor from the start, which made one array-heavy example about 27% smaller.
* **Reproducible builds:** Building the same program twice gives the same firmware. In 0.2.0 the layout of its state could change between builds.

---

## 7. Notable Fixes

* `BandLimitedSaw` no longer outputs silence, and `Impulse` now compiles and fires once per period.
* Arrays local to a loop start from their default, or 0. They used to hold leftover memory.
* Writing to a trigger from a stream now starts its reactions and triggered domains.
* Reactions called from several domains are no longer dropped in some of them.
* Nested reactions can use the entities around them, and entities used only by reactions start at their defaults.
* On AVR, string functions such as `Length` and `Find` return correct numbers.

---

## Known Limitations

* A module can't use a signal declared outside it. Most uses give an error, but one used only as an array index reads as 0. Pass it in through a port.
* The `IO/Console`, `IO/Midi`, `IO/Osc` and `IO/Serial` library modules, and `Exit`, don't work on any system yet. Use `Print` and `PrintLn` for serial text on boards.
* The examples for the `Wiring` and `SaturnM7Cpp` systems don't build with the current toolchain.
